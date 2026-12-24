import time

from ...belief import (
    ALL_ACTIONS,
    belief_result,
    create_initial_belief,
    is_belief_goal,
    parse_partial_percept,
    serialize_belief_path,
)
from ...heuristics import make_manhattan_fn
from ..base import DEFAULT_MAX_NODES, MAX_UI_STEPS, Node, SolveResult
from .belief_bfs import _reconstruct_belief


def belief_dfs(
    initial,
    goal,
    *,
    partial_percept=None,
    max_nodes: int = DEFAULT_MAX_NODES,
    **_,
) -> SolveResult:
    """
    Belief-State DFS (bản Nâng cấp):
    - Dùng Stack O(1) + visited set O(1) trên frozenset Belief State + Node(__slots__).
    - Sắp xếp thứ tự đẩy nhánh con vào Stack theo (số trạng thái |B| nhỏ hơn, tổng Manhattan nhỏ hơn)
      để ưu tiên các hành động làm thu hẹp Belief State (hội tụ nhanh hơn rất nhiều so với DFS mù).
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

    h_fn = make_manhattan_fn(goal)
    frontier = [Node(initial_belief)]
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

        node = frontier.pop()
        expanded += 1

        children = []
        for act in ALL_ACTIONS:
            next_belief = belief_result(node.state, act)
            if next_belief in visited:
                continue
            visited.add(next_belief)
            child = Node(next_belief, parent=node, action=act, depth=node.depth + 1)

            if is_belief_goal(next_belief, goal):
                path_beliefs, moves = _reconstruct_belief(child)
                total_steps = len(moves)
                truncated = total_steps > MAX_UI_STEPS
                if truncated:
                    path_beliefs = path_beliefs[: MAX_UI_STEPS + 1]
                    moves = moves[:MAX_UI_STEPS]
                serialized = serialize_belief_path(path_beliefs)
                return SolveResult(
                    solved=True,
                    states=[b[0] for b in serialized],
                    moves=moves,
                    belief_states=serialized,
                    expanded_nodes=expanded,
                    max_frontier=max_frontier,
                    time_ms=(time.perf_counter() - t0) * 1000,
                    total_steps=total_steps,
                    path_truncated=truncated,
                    message="Thành công.",
                )

            score = (len(next_belief), sum(h_fn(s) for s in next_belief))
            children.append((score, child))

        # Đẩy theo thứ tự giảm dần score -> nút hội tụ mạnh nhất (score nhỏ nhất) nằm trên đỉnh Stack
        children.sort(key=lambda item: item[0], reverse=True)
        for _, child in children:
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
