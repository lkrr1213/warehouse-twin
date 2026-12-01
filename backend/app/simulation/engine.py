"""单实例多机器人固定 Tick 仿真引擎。"""

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.algorithms.astar import astar
from app.algorithms.conflict import MoveIntent, resolve_moves
from app.algorithms.scheduler import assign_waiting_orders
from app.domain.entities import Order, Position, Robot
from app.domain.enums import OrderStatus, RobotStatus, SimulationStatus
from app.domain.warehouse_map import (
    DROPOFF_POINTS,
    PICKUP_POINTS,
    ROBOT_INITIAL_POSITIONS,
    WarehouseMap,
)
from app.models import OrderModel, SimulationRunModel
from app.services.order_service import validate_point_types

logger = logging.getLogger(__name__)

BroadcastCallback = Callable[[dict[str, object]], Awaitable[None]]


class SimulationEngine:
    """管理订单、机器人状态、碰撞安全和异步 Tick 循环。"""

    ALLOWED_SPEEDS = {0.5, 1.0, 2.0, 4.0}

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        broadcast: BroadcastCallback | None = None,
        base_tick_seconds: float = 0.5,
    ) -> None:
        self.warehouse_map = WarehouseMap()
        self.robots = self._new_robots()
        self.orders: list[Order] = []
        self.tick = 0
        self.status = SimulationStatus.STOPPED
        self.speed = 1.0
        self.conflict_count = 0
        self._session_factory = session_factory
        self._broadcast = broadcast
        self._base_tick_seconds = base_tick_seconds
        self._lock = asyncio.Lock()
        self._loop_task: asyncio.Task[None] | None = None
        self._shutdown_requested = False

    @staticmethod
    def _new_robots() -> list[Robot]:
        return [
            Robot(id=index, code=code, position=position, initial_position=position)
            for index, (code, position) in enumerate(ROBOT_INITIAL_POSITIONS.items(), start=1)
        ]

    def _order_by_id(self, order_id: int | None) -> Order | None:
        if order_id is None:
            return None
        return next((order for order in self.orders if order.id == order_id), None)

    async def create_order(
        self,
        pickup_code: str,
        dropoff_code: str,
        priority: int,
    ) -> dict[str, object]:
        """校验并创建一个内存及数据库订单。"""

        if priority not in range(1, 6):
            raise ValueError("优先级必须在 1 到 5 之间")
        validate_point_types(self.warehouse_map, pickup_code, dropoff_code)
        pickup = PICKUP_POINTS[pickup_code]
        dropoff = DROPOFF_POINTS[dropoff_code]

        async with self._lock:
            with self._session_factory() as session:
                record = OrderModel(
                    pickup_x=pickup.x,
                    pickup_y=pickup.y,
                    dropoff_x=dropoff.x,
                    dropoff_y=dropoff.y,
                    priority=priority,
                    status=OrderStatus.WAITING.value,
                    created_tick=self.tick,
                )
                session.add(record)
                session.commit()
                order = Order(
                    id=record.id,
                    pickup=pickup,
                    dropoff=dropoff,
                    priority=priority,
                    created_tick=self.tick,
                )
                self.orders.append(order)
                result = self._serialize_order(order)
            snapshot = self.snapshot()
        await self._safe_broadcast(snapshot)
        return result

    async def start(self) -> dict[str, object]:
        """从停止状态启动仿真循环。"""

        async with self._lock:
            if self.status is not SimulationStatus.STOPPED:
                raise ValueError("只有已停止的仿真可以开始")
            self.status = SimulationStatus.RUNNING
            if self._loop_task is None or self._loop_task.done():
                self._loop_task = asyncio.create_task(self._run_loop(), name="warehouse-simulation")
            snapshot = self.snapshot()
        await self._safe_broadcast(snapshot)
        return snapshot

    async def pause(self) -> dict[str, object]:
        """暂停正在运行的仿真。"""

        async with self._lock:
            if self.status is not SimulationStatus.RUNNING:
                raise ValueError("只有运行中的仿真可以暂停")
            self.status = SimulationStatus.PAUSED
            snapshot = self.snapshot()
        await self._safe_broadcast(snapshot)
        return snapshot

    async def resume(self) -> dict[str, object]:
        """继续已暂停的仿真。"""

        async with self._lock:
            if self.status is not SimulationStatus.PAUSED:
                raise ValueError("只有已暂停的仿真可以继续")
            self.status = SimulationStatus.RUNNING
            snapshot = self.snapshot()
        await self._safe_broadcast(snapshot)
        return snapshot

    async def stop(self) -> dict[str, object]:
        """停止自动推进并保留当前状态。"""

        async with self._lock:
            if self.status is not SimulationStatus.RUNNING:
                raise ValueError("只有运行中的仿真可以停止")
            self.status = SimulationStatus.STOPPED
            snapshot = self.snapshot()
        await self._safe_broadcast(snapshot)
        return snapshot

    async def step(self) -> dict[str, object]:
        """在暂停状态下只推进一个逻辑 Tick，并保持暂停。"""

        async with self._lock:
            if self.status is not SimulationStatus.PAUSED:
                raise ValueError("只有已暂停的仿真可以单步执行")
            snapshot = self.advance_one_tick()
        await self._safe_broadcast(snapshot)
        return snapshot

    async def reset(self) -> dict[str, object]:
        """停止推进并清空内存状态，保留数据库历史。"""

        async with self._lock:
            self.status = SimulationStatus.STOPPED
            self.tick = 0
            self.conflict_count = 0
            self.orders = []
            self.robots = self._new_robots()
            snapshot = self.snapshot()
        await self._safe_broadcast(snapshot)
        return snapshot

    async def set_speed(self, speed: float) -> dict[str, object]:
        """设置仿真运行倍速。"""

        if speed not in self.ALLOWED_SPEEDS:
            raise ValueError("倍速只允许 0.5、1、2 或 4")
        async with self._lock:
            self.speed = float(speed)
            snapshot = self.snapshot()
        await self._safe_broadcast(snapshot)
        return snapshot

    async def tick_once(self) -> dict[str, object]:
        """推进一个 Tick 并广播结果。"""

        async with self._lock:
            snapshot = self.advance_one_tick()
        await self._safe_broadcast(snapshot)
        return snapshot

    def advance_one_tick(self) -> dict[str, object]:
        """同步推进一个 Tick。"""

        self.tick += 1
        assign_waiting_orders(self.warehouse_map, self.orders, self.robots, self.tick)
        busy_robot_ids = {
            robot.id for robot in self.robots if robot.current_order_id is not None
        }

        for robot in self.robots:
            order = self._order_by_id(robot.current_order_id)
            if robot.status in {RobotStatus.PICKING, RobotStatus.DROPPING}:
                robot.action_ticks_remaining -= 1
                if robot.action_ticks_remaining <= 0 and robot.status is RobotStatus.PICKING:
                    robot.status = RobotStatus.MOVING_TO_DROPOFF
                    robot.path = []
                elif robot.action_ticks_remaining <= 0 and robot.status is RobotStatus.DROPPING:
                    if order is not None:
                        order.status = OrderStatus.COMPLETED
                        order.completed_tick = self.tick
                    robot.task_completed_steps = max(
                        robot.task_completed_steps,
                        robot.task_total_steps,
                    )
                    robot.status = RobotStatus.RETURNING_TO_PARK
                    robot.current_order_id = None
                    robot.task_priority = 0
                    robot.path = []
                    robot.wait_ticks = 0

        for robot in self.robots:
            if robot.status is RobotStatus.WAITING and robot.previous_moving_status is not None:
                robot.status = robot.previous_moving_status

        intents: list[MoveIntent] = []
        for robot in self.robots:
            if robot.status not in {
                RobotStatus.MOVING_TO_PICKUP,
                RobotStatus.MOVING_TO_DROPOFF,
                RobotStatus.RETURNING_TO_PARK,
            }:
                continue
            if robot.status is RobotStatus.RETURNING_TO_PARK:
                target = robot.initial_position
            else:
                order = self._order_by_id(robot.current_order_id)
                if order is None:
                    continue
                target = (
                    order.pickup
                    if robot.status is RobotStatus.MOVING_TO_PICKUP
                    else order.dropoff
                )
            should_replan = (
                robot.status is RobotStatus.RETURNING_TO_PARK
                or not robot.path
                or robot.wait_ticks >= 3
            )
            if should_replan and robot.position != target:
                avoid_occupied = (
                    robot.status is RobotStatus.RETURNING_TO_PARK
                    or robot.wait_ticks >= 3
                )
                blocked = (
                    {other.position for other in self.robots if other.id != robot.id}
                    if avoid_occupied
                    else set()
                )
                blocked.discard(target)
                planned = astar(self.warehouse_map, robot.position, target, blocked)
                robot.path = planned if planned is not None else []
            if robot.position != target and not robot.path:
                robot.previous_moving_status = robot.status
                robot.status = RobotStatus.WAITING
                robot.wait_ticks += 1
                continue
            if robot.path:
                intents.append(
                    MoveIntent(
                        robot_id=robot.id,
                        current_position=robot.position,
                        next_position=robot.path[0],
                        order_priority=robot.task_priority,
                        wait_ticks=robot.wait_ticks,
                    )
                )

        resolution = resolve_moves(intents, self.robots)
        self.conflict_count += resolution.conflict_count
        old_positions = {robot.id: robot.position for robot in self.robots}
        robot_by_id = {robot.id: robot for robot in self.robots}

        for intent in intents:
            robot = robot_by_id[intent.robot_id]
            if intent.robot_id in resolution.approved_robot_ids:
                robot.position = intent.next_position
                robot.path.pop(0)
                robot.total_distance += 1
                if robot.current_order_id is not None:
                    robot.task_completed_steps += 1
                robot.wait_ticks = 0
                robot.previous_moving_status = None
            else:
                robot.previous_moving_status = robot.status
                robot.status = RobotStatus.WAITING
                robot.wait_ticks += 1

        for robot in self.robots:
            if robot.id in busy_robot_ids:
                robot.busy_ticks += 1

        for robot in self.robots:
            if (
                robot.status is RobotStatus.RETURNING_TO_PARK
                and robot.position == robot.initial_position
            ):
                robot.status = RobotStatus.IDLE
                robot.path = []
                robot.wait_ticks = 0
                robot.task_total_steps = 0
                robot.task_completed_steps = 0
                robot.previous_moving_status = None
                continue
            order = self._order_by_id(robot.current_order_id)
            if order is None:
                continue
            if robot.status is RobotStatus.MOVING_TO_PICKUP and robot.position == order.pickup:
                robot.status = RobotStatus.PICKING
                robot.action_ticks_remaining = 1
                robot.path = []
                order.status = OrderStatus.IN_PROGRESS
            elif robot.status is RobotStatus.MOVING_TO_DROPOFF and robot.position == order.dropoff:
                robot.status = RobotStatus.DROPPING
                robot.action_ticks_remaining = 1
                robot.path = []

        self._assert_safe_positions(old_positions)
        self._sync_order_records()
        return self.snapshot()

    def _assert_safe_positions(self, old_positions: dict[int, Position]) -> None:
        positions = [robot.position for robot in self.robots]
        if len(positions) != len(set(positions)):
            raise AssertionError("冲突裁决后出现机器人坐标重叠")
        for robot in self.robots:
            if not self.warehouse_map.is_walkable(robot.position):
                raise AssertionError(f"{robot.code} 进入不可通行坐标")
            distance = old_positions[robot.id].manhattan_distance(robot.position)
            if distance not in (0, 1):
                raise AssertionError(f"{robot.code} 单 Tick 移动超过一个网格")

    def _sync_order_records(self) -> None:
        with self._session_factory() as session:
            for order in self.orders:
                record = session.get(OrderModel, order.id)
                if record is None:
                    continue
                record.status = order.status.value
                record.assigned_robot_id = order.assigned_robot_id
                record.assigned_tick = order.assigned_tick
                record.completed_tick = order.completed_tick
            session.commit()

    async def save_run(self) -> dict[str, object]:
        """把当前统计汇总保存为实验记录。"""

        async with self._lock:
            metrics = self.metrics()
            with self._session_factory() as session:
                record = SimulationRunModel(
                    total_ticks=self.tick,
                    total_orders=int(metrics["total_orders"]),
                    completed_orders=int(metrics["completed_orders"]),
                    average_completion_ticks=float(metrics["average_completion_ticks"]),
                    total_distance=int(metrics["total_distance"]),
                    utilization=float(metrics["utilization"]),
                    conflict_count=int(metrics["conflict_count"]),
                )
                session.add(record)
                session.commit()
                return self._serialize_run(record)

    def recent_runs(self, limit: int = 20) -> list[dict[str, object]]:
        """按保存时间倒序返回最近实验记录。"""

        with self._session_factory() as session:
            records = session.scalars(
                select(SimulationRunModel)
                .order_by(SimulationRunModel.id.desc())
                .limit(min(limit, 20))
            ).all()
            return [self._serialize_run(record) for record in records]

    def metrics(self) -> dict[str, int | float]:
        """实时计算当前内存实验指标。"""

        completed = [order for order in self.orders if order.status is OrderStatus.COMPLETED]
        durations = [
            order.completed_tick - order.created_tick
            for order in completed
            if order.completed_tick is not None
        ]
        average = sum(durations) / len(durations) if durations else 0.0
        utilization = sum(robot.busy_ticks for robot in self.robots) / (
            len(self.robots) * max(self.tick, 1)
        )
        return {
            "tick": self.tick,
            "total_orders": len(self.orders),
            "completed_orders": len(completed),
            "waiting_orders": sum(order.status is OrderStatus.WAITING for order in self.orders),
            "active_orders": sum(
                order.status in {OrderStatus.ASSIGNED, OrderStatus.IN_PROGRESS}
                for order in self.orders
            ),
            "average_completion_ticks": round(average, 2),
            "total_distance": sum(robot.total_distance for robot in self.robots),
            "utilization": round(min(max(utilization, 0.0), 1.0), 4),
            "conflict_count": self.conflict_count,
        }

    def snapshot(self) -> dict[str, object]:
        """生成可序列化的当前状态快照。"""

        return {
            "tick": self.tick,
            "simulation_status": self.status.value,
            "speed": self.speed,
            "map": self.warehouse_map.to_dict(),
            "robots": [self._serialize_robot(robot) for robot in self.robots],
            "orders": [self._serialize_order(order) for order in self.orders],
            "metrics": self.metrics(),
        }

    @staticmethod
    def _serialize_robot(robot: Robot) -> dict[str, object]:
        return {
            "id": robot.id,
            "code": robot.code,
            "position": {"x": robot.position.x, "y": robot.position.y},
            "initial_position": {
                "x": robot.initial_position.x,
                "y": robot.initial_position.y,
            },
            "status": robot.status.value,
            "current_order_id": robot.current_order_id,
            "path": [{"x": point.x, "y": point.y} for point in robot.path],
            "total_distance": robot.total_distance,
            "busy_ticks": robot.busy_ticks,
            "wait_ticks": robot.wait_ticks,
            "task_priority": robot.task_priority,
            "task_total_steps": robot.task_total_steps,
            "task_completed_steps": robot.task_completed_steps,
        }

    @staticmethod
    def _point_code(points: dict[str, Position], position: Position) -> str:
        return next(code for code, point in points.items() if point == position)

    def _serialize_order(self, order: Order) -> dict[str, object]:
        return {
            "id": order.id,
            "pickup": {"x": order.pickup.x, "y": order.pickup.y},
            "pickup_code": self._point_code(PICKUP_POINTS, order.pickup),
            "dropoff": {"x": order.dropoff.x, "y": order.dropoff.y},
            "dropoff_code": self._point_code(DROPOFF_POINTS, order.dropoff),
            "priority": order.priority,
            "status": order.status.value,
            "assigned_robot_id": order.assigned_robot_id,
            "created_tick": order.created_tick,
            "assigned_tick": order.assigned_tick,
            "completed_tick": order.completed_tick,
        }

    @staticmethod
    def _serialize_run(record: SimulationRunModel) -> dict[str, object]:
        saved_at: datetime = record.saved_at
        return {
            "id": record.id,
            "saved_at": saved_at.isoformat(),
            "total_ticks": record.total_ticks,
            "total_orders": record.total_orders,
            "completed_orders": record.completed_orders,
            "average_completion_ticks": record.average_completion_ticks,
            "total_distance": record.total_distance,
            "utilization": record.utilization,
            "conflict_count": record.conflict_count,
        }

    async def _safe_broadcast(self, snapshot: dict[str, object]) -> None:
        if self._broadcast is None:
            return
        try:
            await self._broadcast(snapshot)
        except Exception:
            logger.exception("状态广播失败，仿真将继续运行")

    async def _run_loop(self) -> None:
        try:
            while not self._shutdown_requested:
                if self.status is SimulationStatus.RUNNING:
                    await self.tick_once()
                    interval = self._base_tick_seconds / self.speed
                    await asyncio.sleep(interval)
                else:
                    await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            logger.debug("仿真后台任务已取消")
            raise
        except Exception:
            logger.exception("仿真后台任务异常停止")
            self.status = SimulationStatus.PAUSED

    async def shutdown(self) -> None:
        """取消后台任务并释放事件循环资源。"""

        self._shutdown_requested = True
        if self._loop_task is not None and not self._loop_task.done():
            self._loop_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._loop_task
        self._loop_task = None
