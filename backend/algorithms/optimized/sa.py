import math
import random
import time

from ...heuristics import make_manhattan_fn
from ...puzzle import get_neighbors, is_solvable
from ..base import MAX_UI_STEPS, SolveResult


def simulated_annealing(
    initial,
    goal,
    *,
    initial_temp: float = 4.0,
    cooling_rate: float = 0.9992,
    min_temp: float = 0.02,
    max_steps: int = 12_000,
    **_,
) -> SolveResult:
    """
    Simulated Annealing (bản Nâng cấp):
    - Dừng ngay khi chạm Goal (bản Nguyên mẫu dễ nhảy ra khỏi đích lúc nhiệt độ T còn cao).
    - Hiệu chỉnh T0 = 4.0 phù hợp thang delta = ±1 của Manhattan trên 8-Puzzle (thay vì T0 = 100 đi mù hàng trăm bước).
    - Dùng bảng tra cứu Manhattan O(1) + tránh chọn lại `prev_state` để giảm một nửa bước giật lùi vô ích.
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    if initial == goal:
        return SolveResult(
            solved=True,
            states=[list(initial)],
            moves=[],
            expanded_nodes=0,
            max_frontier=1,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Đã ở trạng thái đích.",
        )

    h_fn = make_manhattan_fn(goal)
    current = initial
    cur_h = h_fn(current)
    prev_state = None
    temp = initial_temp
    states = [list(current)]
    moves = []
    expanded = 0

    while expanded < max_steps:
        if current == goal:
            break

        expanded += 1
        neighbors = get_neighbors(current)
        non_back = [nb for nb in neighbors if nb[0] != prev_state]
        next_state, action, tile = random.choice(non_back or neighbors)

        next_h = h_fn(next_state)
        # Tối thiểu hóa h(n) tương đương tối đa hóa value = -h(n) -> delta = cur_h - next_h
        delta = cur_h - next_h

        if delta > 0 or random.random() < math.exp(delta / temp):
            prev_state = current
            current = next_state
            cur_h = next_h
            states.append(list(current))
            moves.append({"move": action, "tile": tile})

        temp *= cooling_rate
        # Khi nhiệt độ quá nguội mà vẫn kẹt chưa về đích -> hâm nóng nhẹ (reheat) để thoát cực trị cục bộ
        if temp < min_temp:
            temp = initial_temp * 0.6

    solved = current == goal
    total_steps = len(moves)
    truncated = total_steps > MAX_UI_STEPS
    if truncated:
        states = states[: MAX_UI_STEPS + 1]
        moves = moves[:MAX_UI_STEPS]

    return SolveResult(
        solved=solved,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=1,
        time_ms=(time.perf_counter() - t0) * 1000,
        total_steps=total_steps,
        path_truncated=truncated,
        message="Thành công." if solved else f"Chưa đạt đích sau {max_steps:,} bước (h = {int(cur_h)}).",
    )
