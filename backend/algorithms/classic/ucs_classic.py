import time

from ...puzzle import DEFAULT_ACTION_COSTS, is_solvable, validate_action_costs
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .bfs_classic import _actions, _result


class _UcsProblem:
    def __init__(self, initial_state, goal_state, actions, result, step_cost):
        self.initial_state = initial_state
        self.goal_state = goal_state
        self.actions = actions
        self.result = result
        self.step_cost = step_cost

    def check_goal(self, state):
        return state == self.goal_state


class _UcsNode:
    def __init__(self, state, parent=None, action=None, tile=None, path_cost=0.0, step_cost=None):
        self.state = state
        self.parent = parent
        self.action = action
        self.tile = tile
        self.path_cost = path_cost
        self.step_cost = step_cost


def _find_node(queue, state):
    for item in queue:
        if item.state == state:
            return item
    return None


def _extract_ucs_solution(node):
    states, moves = [], []
    cur = node
    while cur is not None:
        states.append(list(cur.state))
        if cur.action is not None:
            moves.append({"move": cur.action, "tile": cur.tile, "cost": cur.step_cost})
        cur = cur.parent
    states.reverse()
    moves.reverse()
    return states, moves


def ucs_classic(
    initial,
    goal,
    *,
    action_costs: dict[str, float] | None = None,
    timeout_sec: float = CLASSIC_TIMEOUT_SEC,
    **_,
) -> SolveResult:
    """
    UCS nguyên mẫu học trên lớp (dựa theo Code/UCS-8_puzzle.py):
    PriorityQueue cài bằng list.sort(key=path_cost) O(N log N), dequeue bằng pop(0) O(N),
    tìm & thay thế nút trong frontier bằng find_node() + replace() O(N).
    """
    t0 = time.perf_counter()
    costs = validate_action_costs(action_costs or DEFAULT_ACTION_COSTS)

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _UcsProblem(initial, goal, _actions, _result, lambda _s, act: costs[act])
    frontier = [_UcsNode(problem.initial_state, path_cost=0.0)]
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
                total_cost=node.path_cost,
                message="Thành công.",
            )

        expanded += 1
        explored.add(node.state)

        for act in problem.actions(node.state):
            next_state, moved_tile = problem.result(node.state, act)
            step_c = problem.step_cost(node.state, act)
            child = _UcsNode(
                next_state,
                parent=node,
                action=act,
                tile=moved_tile,
                path_cost=node.path_cost + step_c,
                step_cost=step_c,
            )
            frontier_node = _find_node(frontier, child.state)
            if child.state not in explored and frontier_node is None:
                frontier.append(child)
                frontier.sort(key=lambda item: item.path_cost)
            elif frontier_node is not None and frontier_node.path_cost > child.path_cost:
                idx = frontier.index(frontier_node)
                frontier[idx] = child
                frontier.sort(key=lambda item: item.path_cost)

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
