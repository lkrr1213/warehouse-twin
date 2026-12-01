"""纯 Python 领域实体，不依赖 FastAPI 或 SQLAlchemy。"""

from dataclasses import dataclass, field

from .enums import OrderStatus, RobotStatus


@dataclass(frozen=True, slots=True)
class Position:
    """不可变且可哈希的二维网格坐标。"""

    x: int
    y: int

    def manhattan_distance(self, other: "Position") -> int:
        """返回与另一个坐标的曼哈顿距离。"""

        return abs(self.x - other.x) + abs(self.y - other.y)


@dataclass(slots=True)
class Robot:
    """机器人在仿真中的全部可变状态。"""

    id: int
    code: str
    position: Position
    initial_position: Position
    status: RobotStatus = RobotStatus.IDLE
    current_order_id: int | None = None
    path: list[Position] = field(default_factory=list)
    total_distance: int = 0
    busy_ticks: int = 0
    wait_ticks: int = 0
    task_priority: int = 0
    task_total_steps: int = 0
    task_completed_steps: int = 0
    previous_moving_status: RobotStatus | None = None
    action_ticks_remaining: int = 0


@dataclass(slots=True)
class Order:
    """内存中的搬运订单。"""

    id: int
    pickup: Position
    dropoff: Position
    priority: int
    status: OrderStatus = OrderStatus.WAITING
    assigned_robot_id: int | None = None
    created_tick: int = 0
    assigned_tick: int | None = None
    completed_tick: int | None = None
