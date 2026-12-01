"""四邻域 A* 路径规划。"""

import heapq
from itertools import count

from app.domain.entities import Position
from app.domain.warehouse_map import WarehouseMap


def astar(
    warehouse_map: WarehouseMap,
    start: Position,
    goal: Position,
    blocked_positions: set[Position] | None = None,
) -> list[Position] | None:
    """计算从 ``start`` 到 ``goal`` 的最短路径。

    返回路径不包含起点、包含终点；不可达时返回 ``None``。动态阻塞
    坐标不会被使用，但起点始终允许作为搜索起始位置。
    """

    if start == goal:
        return []
    if not warehouse_map.is_walkable(start) or not warehouse_map.is_walkable(goal):
        return None

    blocked = set(blocked_positions or set())
    blocked.discard(start)
    if goal in blocked:
        return None

    sequence = count()
    open_heap: list[tuple[int, int, int, Position]] = []
    heapq.heappush(open_heap, (start.manhattan_distance(goal), 0, next(sequence), start))
    came_from: dict[Position, Position] = {}
    g_score: dict[Position, int] = {start: 0}
    closed: set[Position] = set()

    while open_heap:
        _, current_cost, _, current = heapq.heappop(open_heap)
        if current in closed:
            continue
        if current == goal:
            path: list[Position] = []
            cursor = goal
            while cursor != start:
                path.append(cursor)
                cursor = came_from[cursor]
            path.reverse()
            return path

        closed.add(current)
        for neighbor in warehouse_map.neighbors(current):
            if neighbor in blocked or neighbor in closed:
                continue
            tentative_cost = current_cost + 1
            if tentative_cost >= g_score.get(neighbor, 2**31):
                continue
            came_from[neighbor] = current
            g_score[neighbor] = tentative_cost
            priority = tentative_cost + neighbor.manhattan_distance(goal)
            heapq.heappush(open_heap, (priority, tentative_cost, next(sequence), neighbor))

    return None
