"""固定仓库地图定义。"""

from dataclasses import dataclass, field

from .entities import Position
from .enums import CellType


PICKUP_POINTS: dict[str, Position] = {
    f"P{index}": Position(x, y)
    for index, (y, x) in enumerate(
        (
            (y, x)
            for y in (3, 6, 10)
            for x in (2, 5, 7, 10, 12, 15)
        ),
        start=1,
    )
}

DROPOFF_POINTS: dict[str, Position] = {
    "D1": Position(17, 12),
    "D2": Position(2, 1),
    "D3": Position(17, 1),
}

ROBOT_INITIAL_POSITIONS: dict[str, Position] = {
    "R1": Position(1, 1),
    "R2": Position(1, 12),
    "R3": Position(18, 1),
}


@dataclass(slots=True)
class WarehouseMap:
    """20×14 固定仓库地图及通行性查询。"""

    width: int = 20
    height: int = 14
    _cells: tuple[tuple[CellType, ...], ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        rows: list[list[CellType]] = []
        pickup_positions = set(PICKUP_POINTS.values())
        dropoff_positions = set(DROPOFF_POINTS.values())
        for y in range(self.height):
            row: list[CellType] = []
            for x in range(self.width):
                position = Position(x, y)
                if x in (0, self.width - 1) or y in (0, self.height - 1):
                    cell = CellType.WALL
                elif x in (3, 4, 8, 9, 13, 14) and 2 <= y <= 11 and y not in (5, 8):
                    cell = CellType.SHELF
                elif position in pickup_positions:
                    cell = CellType.PICKUP
                elif position in dropoff_positions:
                    cell = CellType.DROPOFF
                else:
                    cell = CellType.ROAD
                row.append(cell)
            rows.append(row)
        self._cells = tuple(tuple(row) for row in rows)

    def in_bounds(self, position: Position) -> bool:
        """判断坐标是否在地图范围内。"""

        return 0 <= position.x < self.width and 0 <= position.y < self.height

    def cell_at(self, position: Position) -> CellType:
        """返回坐标处的单元类型；越界坐标按墙处理。"""

        if not self.in_bounds(position):
            return CellType.WALL
        return self._cells[position.y][position.x]

    def is_walkable(self, position: Position) -> bool:
        """判断机器人能否进入指定坐标。"""

        return self.cell_at(position) in {CellType.ROAD, CellType.PICKUP, CellType.DROPOFF}

    def neighbors(self, position: Position) -> tuple[Position, ...]:
        """按固定顺序返回四邻域中的可通行坐标。"""

        candidates = (
            Position(position.x + 1, position.y),
            Position(position.x, position.y + 1),
            Position(position.x - 1, position.y),
            Position(position.x, position.y - 1),
        )
        return tuple(candidate for candidate in candidates if self.is_walkable(candidate))

    def to_dict(self) -> dict[str, object]:
        """返回适合 REST 与 WebSocket 传输的地图结构。"""

        return {
            "width": self.width,
            "height": self.height,
            "cells": [[cell.value for cell in row] for row in self._cells],
            "pickup_points": {
                code: {"x": position.x, "y": position.y}
                for code, position in PICKUP_POINTS.items()
            },
            "dropoff_points": {
                code: {"x": position.x, "y": position.y}
                for code, position in DROPOFF_POINTS.items()
            },
            "robot_initial_positions": {
                code: {"x": position.x, "y": position.y}
                for code, position in ROBOT_INITIAL_POSITIONS.items()
            },
        }
