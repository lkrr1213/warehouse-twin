"""多机器人移动意图的集中冲突裁决。"""

from dataclasses import dataclass

from app.domain.entities import Position, Robot


@dataclass(frozen=True, slots=True)
class MoveIntent:
    """机器人在当前 Tick 想执行的一步移动。"""

    robot_id: int
    current_position: Position
    next_position: Position
    order_priority: int
    wait_ticks: int


@dataclass(frozen=True, slots=True)
class ConflictResult:
    """冲突裁决结果。"""

    approved_robot_ids: frozenset[int]
    waiting_robot_ids: frozenset[int]
    conflict_count: int


def _priority_key(intent: MoveIntent) -> tuple[int, int, int]:
    return (-intent.order_priority, -intent.wait_ticks, intent.robot_id)


def resolve_moves(intents: list[MoveIntent], robots: list[Robot]) -> ConflictResult:
    """集中裁决顶点、边交换和静止占位冲突。

    先为每个目标格选择唯一赢家，再禁止所有边交换，最后迭代移除目标格
    占用者不能安全离开的移动，以支持安全的跟随移动链。
    """

    by_target: dict[Position, list[MoveIntent]] = {}
    by_robot = {intent.robot_id: intent for intent in intents}
    for intent in intents:
        by_target.setdefault(intent.next_position, []).append(intent)

    approved: set[int] = set()
    conflict_count = 0
    for contenders in by_target.values():
        if len(contenders) > 1:
            conflict_count += 1
        winner = min(contenders, key=_priority_key)
        approved.add(winner.robot_id)

    for first in intents:
        for second in intents:
            if first.robot_id >= second.robot_id:
                continue
            if (
                first.next_position == second.current_position
                and second.next_position == first.current_position
            ):
                conflict_count += 1
                approved.discard(first.robot_id)
                approved.discard(second.robot_id)

    occupant_by_position = {robot.position: robot.id for robot in robots}
    changed = True
    while changed:
        changed = False
        for robot_id in tuple(approved):
            target = by_robot[robot_id].next_position
            occupant_id = occupant_by_position.get(target)
            if occupant_id is not None and occupant_id not in approved:
                approved.remove(robot_id)
                changed = True

    all_movers = set(by_robot)
    return ConflictResult(
        approved_robot_ids=frozenset(approved),
        waiting_robot_ids=frozenset(all_movers - approved),
        conflict_count=conflict_count,
    )
