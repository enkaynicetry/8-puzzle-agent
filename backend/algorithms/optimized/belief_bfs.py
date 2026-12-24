from collections import deque
import time

from ...belief import (
    ALL_ACTIONS,
    belief_result,
    create_initial_belief,
    is_belief_goal,
    parse_partial_percept,
    serialize_belief_path,
)
from ..base import DEFAULT_MAX_NODES, Node, SolveResult


def _reconstruct_belief(node: Node):
    path_beliefs = []
    moves = []
    cur = node
    while cur is not None:
        path_beliefs.append(cur.state)
        if cur.action is not None:
            moves.append({"move": cur.action, "tile": None})
        cur = cur.parent
    path_beliefs.reverse()
    moves.reverse()
    return path_beliefs, moves


def belief_bfs(
    initial,
    goal,
    *,
    partial_percept=None,
    max_nodes: int = DEFAULT_MAX_NODES,
    **_,
) -> SolveResult:
    """
    Belief-State BFS (bản Nâng cấp):
    - Dùng deque.popleft() O(1) + visited set O(1) trên frozenset Belief State + Node(__slots__).
    - Kiểm tra đích O(1) (`len(belief) == 1 and goal in belief`) + bỏ qua hành động không làm thay đổi Belief.
    """
    t0 = time.perf_counter()
    percept = parse_partial_percept(partial_percept)
    initial_belief = create_initial_belief(percept, goal)

    if not initial_belief:
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Không có bàn cờ khả giải nào khớp với quan sát.",
        )

    if is_belief_goal(initial_belief, goal):
        serialized = serialize_belief_path([initial_belief])
        return SolveResult(
            solved=True,
            states=[serialized[0][0]],
            moves=[],
            belief_states=serialized,
            expanded_nodes=0,
            max_frontier=1,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Đã ở trạng thái đích.",
        )

    frontier = deque([Node(initial_belief)])
    visited = {initial_belief}
    expanded = 0
    max_frontier = 1

    while frontier:
        if expanded >= max_nodes:
            return SolveResult(
                solved=False,
                belief_states=serialize_belief_path([initial_belief]),
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Vượt giới hạn an toàn {max_nodes:,} nodes.",
            )

        node = frontier.popleft()
        expanded += 1

        for act in ALL_ACTIONS:
            next_belief = belief_result(node.state, act)
            if next_belief in visited:
                continue
            visited.add(next_belief)
            child = Node(next_belief, parent=node, action=act, depth=node.depth + 1)

            if is_belief_goal(next_belief, goal):
                path_beliefs, moves = _reconstruct_belief(child)
                serialized = serialize_belief_path(path_beliefs)
                return SolveResult(
                    solved=True,
                    states=[b[0] for b in serialized],
                    moves=moves,
                    belief_states=serialized,
                    expanded_nodes=expanded,
                    max_frontier=max_frontier,
                    time_ms=(time.perf_counter() - t0) * 1000,
                    message="Thành công.",
                )

            frontier.append(child)

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        belief_states=serialize_belief_path([initial_belief]),
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy kế hoạch hội tụ cho Belief State này.",
    )
