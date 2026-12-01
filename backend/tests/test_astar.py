"""A* 路径规划测试。"""

from app.algorithms.astar import astar
from app.domain.entities import Position
from app.domain.warehouse_map import WarehouseMap


def test_start_equals_goal_returns_empty_path() -> None:
    warehouse_map = WarehouseMap()
    start = Position(1, 1)
    assert astar(warehouse_map, start, start) == []


def test_straight_path_has_correct_length() -> None:
    path = astar(WarehouseMap(), Position(1, 1), Position(6, 1))
    assert path is not None
    assert len(path) == 5
    assert path[-1] == Position(6, 1)


def test_path_goes_around_shelves_and_is_walkable() -> None:
    warehouse_map = WarehouseMap()
    path = astar(warehouse_map, Position(2, 2), Position(5, 2))
    assert path is not None
    assert len(path) > 3
    assert all(warehouse_map.is_walkable(point) for point in path)


def test_dynamic_block_is_not_used() -> None:
    blocked = {Position(2, 1)}
    path = astar(WarehouseMap(), Position(1, 1), Position(5, 1), blocked)
    assert path is not None
    assert blocked.isdisjoint(path)


def test_unreachable_goal_returns_none() -> None:
    blocked = {Position(2, 1), Position(1, 2)}
    path = astar(WarehouseMap(), Position(1, 1), Position(5, 1), blocked)
    assert path is None
