from __future__ import annotations

from typing import Callable

State = tuple[int, ...]


def manhattan_distance(state: State, goal: State) -> int:
    """Khoảng cách Manhattan nguyên mẫu: tính trực tiếp cho mọi Goal State tùy chỉnh."""
    distance = 0
    for idx, tile in enumerate(state):
        if tile != 0:
            goal_idx = goal.index(tile)
            r, c = idx // 3, idx % 3
            gr, gc = goal_idx // 3, goal_idx % 3
            distance += abs(r - gr) + abs(c - gc)
    return distance


def make_manhattan_fn(
    goal: State,
    action_costs: dict[str, float] | None = None,
) -> Callable[[State], float]:
    """
    Tạo hàm tính Manhattan đã dựng sẵn bảng tra cứu `table[tile][idx]` (O(1) mỗi ô, không cần gọi
    `goal.index()` hay `divmod()` trong vòng lặp tìm kiếm).

    Khi truyền `action_costs` (cho A* Nâng cấp), dùng hệ số `min_v = min(UP, DOWN)` và `min_h = min(LEFT, RIGHT)`:
    mỗi bước dịch chuyển thay đổi đúng 1 ô theo hàng (tốn >= min_v) hoặc theo cột (tốn >= min_h),
    nên h(n) vừa chặt hơn Manhattan thường (mở ít node hơn) vừa đảm bảo nhất quán & chấp nhận được (admissible)
    với MỌI bộ chi phí dương tùy chỉnh.
    """
    min_v = min(action_costs["UP"], action_costs["DOWN"]) if action_costs else 1.0
    min_h = min(action_costs["LEFT"], action_costs["RIGHT"]) if action_costs else 1.0

    goal_pos = {val: divmod(idx, 3) for idx, val in enumerate(goal)}
    table = [
        [
            0.0
            if val == 0
            else min_v * abs(idx // 3 - goal_pos[val][0]) + min_h * abs(idx % 3 - goal_pos[val][1])
            for idx in range(9)
        ]
        for val in range(9)
    ]

    def h(state: State) -> float:
        total = 0.0
        for idx, val in enumerate(state):
            total += table[val][idx]
        return total

    return h
