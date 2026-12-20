import time

from ...heuristics import manhattan_distance
from ...puzzle import is_solvable
from ..base import SolveResult
from .bfs_classic import _actions, _result


class _HcProblem:
    def __init__(self, initial_state, goal_state, actions, result, value_fn):
        self.initial_state = initial_state
        self.goal_state = goal_state
        self.actions = actions
        self.result = result
        self.value_fn = value_fn

    def check_goal(self, state):
        return state == self.goal_state

    def value(self, state):
        return self.value_fn(state, self.goal_state)


def hill_climbing_classic(initial, goal, **_) -> SolveResult:
    """
    Steepest-Ascent Hill Climbing nguyên mẫu (theo Code/LocalSearch/HillClimbing-8_puzzle.py):
    - Hàm mục tiêu value(s) = -manhattan_distance(s, goal), luôn chọn láng giềng có value cao nhất.
    - Dừng ngay khi không còn láng giềng nào tốt hơn hẳn (dễ kẹt tại cực trị cục bộ / local maximum).
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _HcProblem(initial, goal, _actions, _result, lambda s, g: -manhattan_distance(s, g))
    current = problem.initial_state
    states = [list(current)]
    moves = []
    expanded = 0

    while True:
        if problem.check_goal(current):
            return SolveResult(
                solved=True,
                states=states,
                moves=moves,
                expanded_nodes=expanded,
                max_frontier=1,
                time_ms=(time.perf_counter() - t0) * 1000,
                message="Thành công.",
            )

        expanded += 1
        successors = []
        for act in problem.actions(current):
            next_state, moved_tile = problem.result(current, act)
            successors.append((next_state, act, moved_tile))

        if not successors:
            break

        best_next, best_act, best_tile = max(successors, key=lambda item: problem.value(item[0]))
        if problem.value(best_next) <= problem.value(current):
            break

        current = best_next
        states.append(list(current))
        moves.append({"move": best_act, "tile": best_tile})

    cur_h = -problem.value(current)
    return SolveResult(
        solved=False,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=1,
        time_ms=(time.perf_counter() - t0) * 1000,
        message=f"Kẹt cực trị cục bộ (h = {cur_h}).",
    )
