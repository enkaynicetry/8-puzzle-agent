import random
import time

from ...heuristics import make_manhattan_fn
from ...puzzle import get_neighbors, is_solvable
from ..base import MAX_UI_STEPS, SolveResult


def hill_climbing(
    initial,
    goal,
    *,
    max_steps: int = 3_000,
    **_,
) -> SolveResult:
    """
    Hill Climbing (bản Nâng cấp — Steepest-Ascent + Iterated Local Search thoát cực trị):
    - Dùng bảng tra cứu Manhattan O(1) thay vì tính lại toàn bộ khoảng cách mỗi bước.
    - Trên 8-Puzzle, Manhattan đổi tính chẵn/lẻ sau mỗi bước (delta = ±1) nên mọi điểm kẹt đều là
      cực trị cục bộ chặt (không có plateau). Khi kẹt, thực hiện cú nhiễu loạn ngắn (random walk hợp lệ
      tránh quay lại ngay bước trước) để nhảy khỏi hố cực trị mà vẫn giữ bộ nhớ O(1) và lộ trình liên tục.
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
    states = [list(current)]
    moves = []
    expanded = 0
    stuck_count = 0

    while expanded < max_steps:
        if current == goal:
            break

        expanded += 1
        neighbors = get_neighbors(current)
        best_h = float("inf")
        best_candidates = []

        for next_state, action, tile in neighbors:
            nh = h_fn(next_state)
            if nh < best_h:
                best_h = nh
                best_candidates = [(next_state, action, tile)]
            elif nh == best_h:
                best_candidates.append((next_state, action, tile))

        if best_h < cur_h:
            # Có hướng xuống dốc thực sự -> chọn ngẫu nhiên khi hòa để tránh rơi lặp vào cùng 1 hố cực trị
            next_state, action, tile = random.choice(best_candidates)
            prev_state = current
            current = next_state
            cur_h = best_h
            states.append(list(current))
            moves.append({"move": action, "tile": tile})
        else:
            # Kẹt cực trị cục bộ -> thực hiện random-walk ngắn (2..4 bước hợp lệ) để thoát hố
            stuck_count += 1
            walk_len = min(2 + (stuck_count % 3), max_steps - expanded)
            for _ in range(walk_len):
                nbs = get_neighbors(current)
                non_back = [nb for nb in nbs if nb[0] != prev_state]
                next_state, action, tile = random.choice(non_back or nbs)
                prev_state = current
                current = next_state
                cur_h = h_fn(current)
                states.append(list(current))
                moves.append({"move": action, "tile": tile})
                expanded += 1
                if current == goal:
                    break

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
