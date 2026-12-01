"""移动冲突集中裁决测试。"""

from app.algorithms.conflict import MoveIntent, resolve_moves
from app.domain.entities import Position, Robot


def robot(robot_id: int, x: int, y: int) -> Robot:
    position = Position(x, y)
    return Robot(robot_id, f"R{robot_id}", position, position)


def intent(robot_id: int, current: Position, target: Position, priority: int = 3) -> MoveIntent:
    return MoveIntent(robot_id, current, target, priority, 0)


def test_vertex_conflict_approves_only_priority_winner() -> None:
    robots = [robot(1, 1, 1), robot(2, 2, 2)]
    intents = [
        intent(1, Position(1, 1), Position(2, 1), 5),
        intent(2, Position(2, 2), Position(2, 1), 2),
    ]
    result = resolve_moves(intents, robots)
    assert result.approved_robot_ids == {1}
    assert result.waiting_robot_ids == {2}
    assert result.conflict_count == 1


def test_edge_swap_makes_both_wait() -> None:
    robots = [robot(1, 1, 1), robot(2, 2, 1)]
    intents = [
        intent(1, Position(1, 1), Position(2, 1)),
        intent(2, Position(2, 1), Position(1, 1)),
    ]
    result = resolve_moves(intents, robots)
    assert result.approved_robot_ids == set()
    assert result.waiting_robot_ids == {1, 2}
    assert result.conflict_count == 1


def test_cannot_enter_cell_occupied_by_stationary_robot() -> None:
    robots = [robot(1, 1, 1), robot(2, 2, 1)]
    result = resolve_moves(
        [intent(1, Position(1, 1), Position(2, 1))],
        robots,
    )
    assert result.approved_robot_ids == set()


def test_multiple_non_conflicting_moves_are_approved() -> None:
    robots = [robot(1, 1, 1), robot(2, 5, 1)]
    intents = [
        intent(1, Position(1, 1), Position(2, 1)),
        intent(2, Position(5, 1), Position(6, 1)),
    ]
    result = resolve_moves(intents, robots)
    assert result.approved_robot_ids == {1, 2}


def test_approved_following_chain_keeps_positions_unique() -> None:
    robots = [robot(1, 1, 1), robot(2, 2, 1), robot(3, 3, 1)]
    intents = [
        intent(1, Position(1, 1), Position(2, 1)),
        intent(2, Position(2, 1), Position(3, 1)),
        intent(3, Position(3, 1), Position(4, 1)),
    ]
    result = resolve_moves(intents, robots)
    positions = {
        next(item.next_position for item in intents if item.robot_id == item_id)
        if item_id in result.approved_robot_ids
        else next(item.current_position for item in intents if item.robot_id == item_id)
        for item_id in (1, 2, 3)
    }
    assert len(positions) == 3
