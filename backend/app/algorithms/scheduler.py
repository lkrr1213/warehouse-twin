"""最近空闲机器人贪心调度算法。"""

from app.domain.entities import Order, Position, Robot
from app.domain.enums import OrderStatus, RobotStatus
from app.domain.warehouse_map import WarehouseMap

from .astar import astar


def assign_waiting_orders(
    warehouse_map: WarehouseMap,
    orders: list[Order],
    robots: list[Robot],
    current_tick: int,
) -> list[tuple[Order, Robot]]:
    """按优先级和最短取货路径为等待订单分配空闲机器人。

    函数直接更新传入的领域实体，并返回本 Tick 产生的 ``(订单, 机器人)``
    分配对。一个机器人在一次调用中最多接收一个订单。
    """

    waiting_orders = sorted(
        (order for order in orders if order.status is OrderStatus.WAITING),
        key=lambda order: (-order.priority, order.created_tick, order.id),
    )
    available = {
        robot.id: robot
        for robot in robots
        if robot.status is RobotStatus.IDLE and robot.current_order_id is None
    }
    assignments: list[tuple[Order, Robot]] = []

    for order in waiting_orders:
        delivery_path = astar(warehouse_map, order.pickup, order.dropoff)
        if delivery_path is None:
            continue
        candidates: list[tuple[int, int, int, Robot, list[Position]]] = []
        for robot in available.values():
            path = astar(warehouse_map, robot.position, order.pickup)
            if path is not None:
                candidates.append((len(path), robot.total_distance, robot.id, robot, path))
        if not candidates:
            continue

        _, _, _, robot, path = min(candidates, key=lambda item: item[:3])
        order.status = OrderStatus.ASSIGNED
        order.assigned_robot_id = robot.id
        order.assigned_tick = current_tick
        robot.current_order_id = order.id
        robot.task_priority = order.priority
        robot.status = RobotStatus.MOVING_TO_PICKUP
        robot.path = list(path)
        robot.task_total_steps = len(path) + len(delivery_path)
        robot.task_completed_steps = 0
        robot.wait_ticks = 0
        robot.previous_moving_status = None
        assignments.append((order, robot))
        del available[robot.id]

    return assignments
