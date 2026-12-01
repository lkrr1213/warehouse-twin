"""机器人状态机和指标测试。"""

from app.domain.entities import Position
from app.domain.enums import OrderStatus, RobotStatus
from app.domain.warehouse_map import DROPOFF_POINTS, PICKUP_POINTS


def test_assignment_enters_moving_or_picking(engine, add_order) -> None:
    order = add_order(pickup=PICKUP_POINTS["P1"], dropoff=DROPOFF_POINTS["D1"])
    engine.advance_one_tick()
    robot = next(item for item in engine.robots if item.id == order.assigned_robot_id)
    assert robot.status in {RobotStatus.MOVING_TO_PICKUP, RobotStatus.PICKING}
    assert order.status in {OrderStatus.ASSIGNED, OrderStatus.IN_PROGRESS}


def test_pickup_consumes_one_tick_then_moves_to_dropoff(engine, add_order) -> None:
    order = add_order(pickup=PICKUP_POINTS["P1"], dropoff=DROPOFF_POINTS["D1"])
    for _ in range(20):
        engine.advance_one_tick()
        robot = next(item for item in engine.robots if item.id == order.assigned_robot_id)
        if robot.status is RobotStatus.PICKING:
            break
    assert robot.status is RobotStatus.PICKING
    pickup_position = robot.position
    engine.advance_one_tick()
    assert robot.status is RobotStatus.MOVING_TO_DROPOFF
    assert robot.position.manhattan_distance(pickup_position) == 1


def test_dropoff_completes_order_and_robot_returns_to_park(engine, add_order) -> None:
    order = add_order(pickup=PICKUP_POINTS["P1"], dropoff=DROPOFF_POINTS["D2"])
    for _ in range(120):
        engine.advance_one_tick()
        robot = next(item for item in engine.robots if item.id == order.assigned_robot_id)
        if order.status is OrderStatus.COMPLETED and robot.status is RobotStatus.IDLE:
            break
    robot = next(item for item in engine.robots if item.id == order.assigned_robot_id)
    assert order.status is OrderStatus.COMPLETED
    assert order.completed_tick is not None
    assert robot.status is RobotStatus.IDLE
    assert robot.current_order_id is None
    assert robot.position == robot.initial_position


def test_multiple_orders_to_same_dropoff_do_not_deadlock(engine, add_order) -> None:
    orders = [
        add_order(pickup=PICKUP_POINTS["P1"], dropoff=DROPOFF_POINTS["D1"], priority=1),
        add_order(pickup=PICKUP_POINTS["P2"], dropoff=DROPOFF_POINTS["D1"], priority=2),
        add_order(pickup=PICKUP_POINTS["P3"], dropoff=DROPOFF_POINTS["D1"], priority=3),
        add_order(pickup=PICKUP_POINTS["P2"], dropoff=DROPOFF_POINTS["D1"], priority=2),
        add_order(pickup=PICKUP_POINTS["P1"], dropoff=DROPOFF_POINTS["D1"], priority=1),
    ]

    for _ in range(500):
        engine.advance_one_tick()
        if all(order.status is OrderStatus.COMPLETED for order in orders) and all(
            robot.status is RobotStatus.IDLE for robot in engine.robots
        ):
            break

    diagnostic = {
        "tick": engine.tick,
        "robots": [
            (
                robot.code,
                robot.status.value,
                robot.position,
                robot.current_order_id,
                robot.wait_ticks,
                robot.path[0] if robot.path else None,
                len(robot.path),
            )
            for robot in engine.robots
        ],
        "orders": [(order.id, order.status.value, order.assigned_robot_id) for order in orders],
    }
    assert all(order.status is OrderStatus.COMPLETED for order in orders), diagnostic
    assert all(robot.status is RobotStatus.IDLE for robot in engine.robots), diagnostic
    assert all(robot.position == robot.initial_position for robot in engine.robots), diagnostic


def test_waiting_robot_restores_previous_moving_state(engine, add_order) -> None:
    order = add_order(pickup=PICKUP_POINTS["P3"], dropoff=DROPOFF_POINTS["D1"])
    robot = engine.robots[0]
    order.status = OrderStatus.ASSIGNED
    order.assigned_robot_id = robot.id
    robot.current_order_id = order.id
    robot.task_priority = order.priority
    robot.status = RobotStatus.WAITING
    robot.previous_moving_status = RobotStatus.MOVING_TO_PICKUP
    robot.wait_ticks = 1
    robot.path = [Position(2, 1), Position(3, 1)]
    engine.advance_one_tick()
    assert robot.status is RobotStatus.MOVING_TO_PICKUP
    assert robot.position == Position(2, 1)
    assert robot.wait_ticks == 0


def test_metrics_are_derived_from_real_state(engine, add_order) -> None:
    add_order(pickup=PICKUP_POINTS["P1"], dropoff=DROPOFF_POINTS["D1"])
    engine.advance_one_tick()
    metrics = engine.metrics()
    assert metrics["total_orders"] == 1
    assert metrics["active_orders"] == 1
    assert metrics["total_distance"] == 1
    assert 0 < metrics["utilization"] <= 1
