"""系统使用的枚举定义。"""

from enum import Enum


class CellType(str, Enum):
    """仓库网格类型。"""

    ROAD = "ROAD"
    SHELF = "SHELF"
    PICKUP = "PICKUP"
    DROPOFF = "DROPOFF"
    WALL = "WALL"


class RobotStatus(str, Enum):
    """机器人运行状态。"""

    IDLE = "IDLE"
    MOVING_TO_PICKUP = "MOVING_TO_PICKUP"
    PICKING = "PICKING"
    MOVING_TO_DROPOFF = "MOVING_TO_DROPOFF"
    DROPPING = "DROPPING"
    RETURNING_TO_PARK = "RETURNING_TO_PARK"
    WAITING = "WAITING"


class OrderStatus(str, Enum):
    """搬运订单状态。"""

    WAITING = "WAITING"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class SimulationStatus(str, Enum):
    """仿真循环状态。"""

    STOPPED = "STOPPED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
