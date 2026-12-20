import math
import random
import time

from ...heuristics import manhattan_distance
from ...puzzle import is_solvable
from ..base import MAX_UI_STEPS, SolveResult
from .bfs_classic import _actions, _result
from .hill_climbing_classic import _HcProblem


def _schedule(t: int, initial_temp: float = 100.0, cooling_rate: float = 0.99, min_temp: float = 1e-3) -> float:
    temperature = initial_temp * (cooling_rate ** t)
    return 0.0 if temperature < min_temp else temperature


def simulated_annealing_classic(initial, goal, **_) -> SolveResult:
    """
    Simulated Annealing nguyên mẫu (theo Code/LocalSearch/SimilatedAnnealing-8_puzzle.py):
    - Lịch làm nguội T = 100 * 0.99^t (dừng khi T < 1e-3), chấp nhận bước xấu với xác suất exp(delta / T).
    - Không dừng sớm khi chạm Goal (đúng nguyên mẫu) -> dễ nhảy ra khỏi đích lúc T còn cao.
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
    t = 1

    while True:
        temp = _schedule(t)
        if temp == 0.0:
            break

        expanded += 1
        acts = problem.actions(current)
        if not acts:
            break

        act = random.choice(acts)
        next_state, moved_tile = problem.result(current, act)
        delta = problem.value(next_state) - problem.value(current)

        if delta > 0 or random.random() < math.exp(delta / temp):
            current = next_state
            states.append(list(current))
            moves.append({"move": act, "tile": moved_tile})

        t += 1

    solved = problem.check_goal(current)
    total_steps = len(moves)
    truncated = total_steps > MAX_UI_STEPS
    if truncated:
        states = states[: MAX_UI_STEPS + 1]
        moves = moves[:MAX_UI_STEPS]

    cur_h = -problem.value(current)
    return SolveResult(
        solved=solved,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=1,
        time_ms=(time.perf_counter() - t0) * 1000,
        total_steps=total_steps,
        path_truncated=truncated,
        message="Thành công." if solved else f"Dừng khi T = 0 (h = {cur_h}).",
    )
