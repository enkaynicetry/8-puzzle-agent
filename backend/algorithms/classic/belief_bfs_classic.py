import time

from ...belief import (
    ALL_ACTIONS,
    belief_result,
    create_initial_belief,
    parse_partial_percept,
    serialize_belief_path,
)
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult


class _BeliefProblem:
    def __init__(self, initial_belief, goal_state):
        self.initial_state = initial_belief
        self.goal_state = goal_state

    def check_goal(self, belief_state):
        return all(state == self.goal_state for state in belief_state)

    def actions(self, _belief_state):
        return list(ALL_ACTIONS)

    def result(self, belief_state, action):
        return belief_result(belief_state, action)


class _BeliefNode:
    def __init__(self, state, parent=None, action=None):
        self.state = state
        self.parent = parent
        self.action = action


def _extract_belief_solution(node: _BeliefNode):
    path_beliefs = []
    path_actions = []
    cur = node
    while cur is not None:
        path_beliefs.append(cur.state)
        if cur.action is not None:
            path_actions.append({"move": cur.action, "tile": None})
        cur = cur.parent
    path_beliefs.reverse()
    path_actions.reverse()
    return path_beliefs, path_actions


def belief_bfs_classic(
    initial,
    goal,
    *,
    partial_percept=None,
    timeout_sec: float = CLASSIC_TIMEOUT_SEC,
    **_,
) -> SolveResult:
    """
    Belief-State BFS nguyên mẫu (theo Code/ComplexEnvironmentSearch/Belief-BFS-8_puzzle.py):
    Tìm kế hoạch đồng nhất (Conformant Plan) dùng Queue bằng list.pop(0) O(N) + quét frontier O(N).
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

        node = frontier.pop(0)
        expanded += 1
        explored.add(node.state)

        for act in problem.actions(node.state):
            child = _BeliefNode(problem.result(node.state, act), parent=node, action=act)
            in_frontier = any(item.state == child.state for item in frontier)
            if child.state not in explored and not in_frontier:
                if problem.check_goal(child.state):
                    path_beliefs, moves = _extract_belief_solution(child)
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
