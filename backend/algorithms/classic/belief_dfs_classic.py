import time

from ...belief import create_initial_belief, parse_partial_percept, serialize_belief_path
from ..base import CLASSIC_TIMEOUT_SEC, MAX_UI_STEPS, SolveResult
from .belief_bfs_classic import _BeliefNode, _BeliefProblem, _extract_belief_solution


def belief_dfs_classic(
    initial,
    goal,
    *,
    partial_percept=None,
    timeout_sec: float = CLASSIC_TIMEOUT_SEC,
    **_,
) -> SolveResult:
    """
    Belief-State DFS nguyên mẫu (theo Code/ComplexEnvironmentSearch/Belief-DFS-8_puzzle.py):
    Duyệt sâu trên không gian Belief State bằng Stack + frontier_states + explored.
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

    problem = _BeliefProblem(initial_belief, goal)
    root = _BeliefNode(problem.initial_state)

    if problem.check_goal(root.state):
        serialized = serialize_belief_path([root.state])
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

    frontier = [root]
    frontier_states = {root.state}
    explored = set()
    expanded = 0
    max_frontier = 1

    while len(frontier) > 0:
        if time.perf_counter() - t0 >= timeout_sec:
            return SolveResult(
                solved=False,
                belief_states=serialize_belief_path([initial_belief]),
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Quá thời gian ({timeout_sec:g}s).",
            )

        node = frontier.pop()
        frontier_states.remove(node.state)
        expanded += 1
        explored.add(node.state)

        for act in problem.actions(node.state):
            child = _BeliefNode(problem.result(node.state, act), parent=node, action=act)
            if child.state not in explored and child.state not in frontier_states:
                if problem.check_goal(child.state):
                    path_beliefs, moves = _extract_belief_solution(child)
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
                frontier.append(child)
                frontier_states.add(child.state)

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
