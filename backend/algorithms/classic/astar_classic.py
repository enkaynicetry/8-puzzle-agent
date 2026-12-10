import time

from ...heuristics import manhattan_distance
from ...puzzle import DEFAULT_ACTION_COSTS, is_solvable, validate_action_costs
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .bfs_classic import _actions, _result
from .ucs_classic import _extract_ucs_solution


class _AstarProblem:
    def __init__(self, initial_state, goal_state, actions, result, step_cost, heuristic):
        self.initial_state = initial_state
        self.goal_state = goal_state
        self.actions = actions
        self.result = result
        self.step_cost = step_cost
        self.heuristic = heuristic

    def check_goal(self, state):
        return state == self.goal_state

    def h(self, state):
        return self.heuristic(state, self.goal_state)


class _AstarNode:
    def __init__(self, state, parent=None, action=None, tile=None, g=0.0, h=0.0, step_cost=None):
        self.state = state
        self.parent = parent
        self.action = action
        self.tile = tile
        self.g = g
        self.h = h
        self.f = g + h
        self.step_cost = step_cost


def _find(queue, state):
    for item in queue:
        if item.state == state:
            return item
    return None


def astar_classic(
    initial,
    goal,
    *,
    action_costs: dict[str, float] | None = None,
    timeout_sec: float = CLASSIC_TIMEOUT_SEC,
    **_,
) -> SolveResult:
    """
    A* Search nguyên mẫu (theo Code/InformedSearch/Astar-8_puzzle.py):
    f(n) = g(n) + h(n) với h(n) là Manhattan thường; PriorityQueue dùng list.sort(key=f) O(N log N) + find/remove O(N).
    """
    t0 = time.perf_counter()
    costs = validate_action_costs(action_costs or DEFAULT_ACTION_COSTS)

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _AstarProblem(
        initial,
        goal,
        _actions,
        _result,
        lambda _s, act: costs[act],
        manhattan_distance,
    )
    frontier = [_AstarNode(problem.initial_state, g=0.0, h=problem.h(problem.initial_state))]
    explored = set()
    expanded = 0
    max_frontier = 1

    while len(frontier) > 0:
        if time.perf_counter() - t0 >= timeout_sec:
            return SolveResult(
                solved=False,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Quá thời gian ({timeout_sec:g}s).",
            )

        node = frontier.pop(0)
        if problem.check_goal(node.state):
            states, moves = _extract_ucs_solution(node)
            return SolveResult(
                solved=True,
                states=states,
                moves=moves,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                total_cost=node.g,
                message="Thành công.",
            )

        expanded += 1
        explored.add(node.state)

        for act in problem.actions(node.state):
            next_state, moved_tile = problem.result(node.state, act)
            step_c = problem.step_cost(node.state, act)
            child = _AstarNode(
                next_state,
                parent=node,
                action=act,
                tile=moved_tile,
                g=node.g + step_c,
                h=problem.h(next_state),
                step_cost=step_c,
            )
            existing = _find(frontier, child.state)
            if child.state not in explored and existing is None:
                frontier.append(child)
                frontier.sort(key=lambda item: item.f)
            elif existing is not None and child.f < existing.f:
                frontier.remove(existing)
                frontier.append(child)
                frontier.sort(key=lambda item: item.f)

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
