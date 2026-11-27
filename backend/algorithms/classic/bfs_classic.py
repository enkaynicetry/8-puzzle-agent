import time

from ...puzzle import is_solvable
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult

_MOVE_OFFSETS = {"UP": -3, "DOWN": 3, "LEFT": -1, "RIGHT": 1}


class _Problem:
    def __init__(self, initial_state, goal, actions, result):
        self.initial_state = initial_state
        self.goal = goal
        self.actions = actions
        self.result = result

    def check_goal(self, state):
        return state == self.goal


class _Node:
    def __init__(self, state, parent=None, action=None, tile=None):
        self.state = state
        self.parent = parent
        self.action = action
        self.tile = tile


def _actions(state):
    blank = state.index(0)
    row, col = blank // 3, blank % 3
    acts = []
    if row > 0:
        acts.append("UP")
    if row < 2:
        acts.append("DOWN")
    if col > 0:
        acts.append("LEFT")
    if col < 2:
        acts.append("RIGHT")
    return acts


def _result(state, action):
    i = state.index(0)
    j = i + _MOVE_OFFSETS[action]
    s = list(state)
    moved_tile = s[j]
    s[i], s[j] = moved_tile, 0
    return tuple(s), moved_tile


def _extract_solution(node):
    states, moves = [], []
    cur = node
    while cur is not None:
        states.append(list(cur.state))
        if cur.action is not None:
            moves.append({"move": cur.action, "tile": cur.tile})
        cur = cur.parent
    states.reverse()
    moves.reverse()
    return states, moves


def bfs_classic(initial, goal, *, timeout_sec: float = CLASSIC_TIMEOUT_SEC, **_) -> SolveResult:
    """BFS nguyên mẫu (list.pop(0) O(N) + quét tuyến tính in_frontier O(N))."""
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _Problem(initial, goal, _actions, _result)
    node = _Node(problem.initial_state)
    if problem.check_goal(node.state):
        return SolveResult(
            solved=True,
            states=[list(initial)],
            moves=[],
            expanded_nodes=0,
            max_frontier=1,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Đã ở trạng thái đích.",
        )

    frontier = [node]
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
        expanded += 1
        explored.add(node.state)

        for act in problem.actions(node.state):
            next_state, moved_tile = problem.result(node.state, act)
            child = _Node(next_state, parent=node, action=act, tile=moved_tile)
            in_frontier = any(f.state == child.state for f in frontier)
            if child.state not in explored and not in_frontier:
                if problem.check_goal(child.state):
                    states, moves = _extract_solution(child)
                    return SolveResult(
                        solved=True,
                        states=states,
                        moves=moves,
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
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
