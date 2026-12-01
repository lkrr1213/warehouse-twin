"""贪心任务分配测试。"""

from app.algorithms.scheduler import assign_waiting_orders
from app.domain.entities import Order, Position, Robot
from app.domain.enums import OrderStatus, RobotStatus
from app.domain.warehouse_map import WarehouseMap


def make_robot(robot_id: int, position: Position, **changes) -> Robot:
    robot = Robot(robot_id, f"R{robot_id}", position, position)
    for name, value in changes.items():
        setattr(robot, name, value)
    return robot


def make_order(order_id: int, pickup: Position, priority: int = 3) -> Order:
    return Order(order_id, pickup, Position(17, 12), priority)


def test_selects_robot_with_shortest_path() -> None:
    robots = [make_robot(1, Position(1, 1)), make_robot(2, Position(10, 1))]
    order = make_order(1, Position(2, 1))
    assignments = assign_waiting_orders(WarehouseMap(), [order], robots, 1)
    assert assignments[0][1].id == 1
    assert order.assigned_robot_id == 1
    assert robots[0].task_total_steps > 0
    assert robots[0].task_completed_steps == 0


def test_does_not_select_non_idle_robot() -> None:
    robots = [
        make_robot(1, Position(1, 1), status=RobotStatus.PICKING, current_order_id=99),
        make_robot(2, Position(10, 1)),
    ]
    order = make_order(1, Position(2, 1))
    assign_waiting_orders(WarehouseMap(), [order], robots, 1)
    assert order.assigned_robot_id == 2


def test_higher_priority_order_is_assigned_first() -> None:
    robot = make_robot(1, Position(1, 1))
    low = make_order(1, Position(2, 1), priority=1)
    high = make_order(2, Position(17, 1), priority=5)
    assign_waiting_orders(WarehouseMap(), [low, high], [robot], 1)
    assert high.status is OrderStatus.ASSIGNED
    assert low.status is OrderStatus.WAITING


def test_ties_use_total_distance_then_id() -> None:
    robots = [
        make_robot(1, Position(1, 1), total_distance=8),
        make_robot(2, Position(3, 1), total_distance=2),
        make_robot(3, Position(3, 1), total_distance=2),
    ]
    order = make_order(1, Position(2, 1))
    assign_waiting_orders(WarehouseMap(), [order], robots, 1)
    assert order.assigned_robot_id == 2
