import time

from ...heuristics import manhattan_distance
from ...puzzle import is_solvable
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .bfs_classic import _actions, _extract_solution, _result


class _GbfsProblem:
    def __init__(self, initial_state, goal_state, actions, result, heuristic):
        self.initial_state = initial_state
        self.goal_state = goal_state
        self.actions = actions
        self.result = result
        self.heuristic = heuristic

    def check_goal(self, state):
        return state == self.goal_state

    def h(self, state):
        return self.heuristic(state, self.goal_state)


class _GbfsNode:
    def __init__(self, state, parent=None, action=None, tile=None, h=0):
        self.state = state
        self.parent = parent
        self.action = action
        self.tile = tile
        self.h = h


def _find(queue, state):
    for item in queue:
        if item.state == state:
            return item
    return None


def gbfs_classic(initial, goal, *, timeout_sec: float = CLASSIC_TIMEOUT_SEC, **_) -> SolveResult:
    """
    Greedy Best-First Search nguyên mẫu (theo Code/InformedSearch/GBFS-8_puzzle.py):
    PriorityQueue cài bằng list.sort(key=h) O(N log N), pop(0) O(N), find() O(N), h(n) = Manhattan.
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _GbfsProblem(initial, goal, _actions, _result, manhattan_distance)
    frontier = [_GbfsNode(problem.initial_state, h=problem.h(problem.initial_state))]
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
            states, moves = _extract_solution(node)
            return SolveResult(
                solved=True,
                states=states,
                moves=moves,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message="Thành công.",
            )

        expanded += 1
        explored.add(node.state)

        for act in problem.actions(node.state):
            next_state, moved_tile = problem.result(node.state, act)
            child = _GbfsNode(next_state, parent=node, action=act, tile=moved_tile, h=problem.h(next_state))
            existing = _find(frontier, child.state)
            if child.state not in explored and existing is None:
                frontier.append(child)
                frontier.sort(key=lambda item: item.h)
            elif existing is not None and child.h < existing.h:
                frontier.remove(existing)
                frontier.append(child)
                frontier.sort(key=lambda item: item.h)

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
