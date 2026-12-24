from __future__ import annotations

from itertools import permutations

from .puzzle import is_solvable

State = tuple[int, ...]

DEFAULT_PARTIAL_PERCEPT: list[int | str] = [1, 2, 3, 4, 5, 6, "?", "?", "?"]
MAX_HIDDEN_CELLS = 4

_MOVE_OFFSETS = {"UP": -3, "DOWN": 3, "LEFT": -1, "RIGHT": 1}
ALL_ACTIONS = ("UP", "DOWN", "LEFT", "RIGHT")


def parse_partial_percept(tokens: list[int | str] | tuple[int | str, ...] | None) -> tuple[int | str, ...]:
    """Chuẩn hóa và kiểm tra quan sát bán phần gồm đúng 9 phần tử (0..8 hoặc '?'), tối đa 4 ô bị che."""
    raw = DEFAULT_PARTIAL_PERCEPT if tokens is None else tokens
    if len(raw) != 9:
        raise ValueError("Quan sát bán phần phải gồm đúng 9 phần tử (số 0-8 hoặc '?').")

    parsed: list[int | str] = []
    seen_nums: set[int] = set()
    hidden_count = 0

    for item in raw:
        if isinstance(item, str) and item.strip() == "?":
            hidden_count += 1
            parsed.append("?")
        else:
            try:
                num = int(item)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Giá trị không hợp lệ trong quan sát: '{item}'. Chỉ chấp nhận 0-8 hoặc '?'.") from exc
            if num < 0 or num > 8:
                raise ValueError("Các ô đã biết phải nằm trong khoảng 0 đến 8.")
            if num in seen_nums:
                raise ValueError(f"Số {num} bị lặp lại trong quan sát ban đầu.")
            seen_nums.add(num)
            parsed.append(num)

    if hidden_count > MAX_HIDDEN_CELLS:
        raise ValueError(f"Chỉ hỗ trợ tối đa {MAX_HIDDEN_CELLS} ô bị che '?' để tránh bùng nổ tập Belief State.")

    return tuple(parsed)


def physical_result(state: State, action: str) -> State:
    """Mô hình vật lý môi trường mù/bán phần: nếu ô trống đụng biên thì giữ nguyên trạng thái (đứng yên)."""
    blank = state.index(0)
    row, col = divmod(blank, 3)

    if action == "UP" and row == 0:
        return state
    if action == "DOWN" and row == 2:
        return state
    if action == "LEFT" and col == 0:
        return state
    if action == "RIGHT" and col == 2:
        return state

    target_idx = blank + _MOVE_OFFSETS[action]
    board = list(state)
    board[blank], board[target_idx] = board[target_idx], board[blank]
    return tuple(board)


def belief_result(belief_state: frozenset[State], action: str) -> frozenset[State]:
    """Áp dụng cùng một hành động lên mọi bàn cờ khả dĩ trong Belief State."""
    return frozenset(physical_result(state, action) for state in belief_state)


def is_belief_goal(belief_state: frozenset[State], goal: State) -> bool:
    return len(belief_state) == 1 and goal in belief_state


def create_initial_belief(partial_percept: tuple[int | str, ...], goal: State) -> frozenset[State]:
    """Sinh toàn bộ các bàn cờ hợp lệ khớp với `partial_percept` và có thể giải về `goal`."""
    hidden_indices = [i for i, val in enumerate(partial_percept) if val == "?"]
    known_tiles = {val for val in partial_percept if val != "?"}
    missing_tiles = [tile for tile in range(9) if tile not in known_tiles]

    belief: set[State] = set()
    for perm in permutations(missing_tiles):
        board = list(partial_percept)
        for idx, tile in zip(hidden_indices, perm):
            board[idx] = tile
        candidate = tuple(board)
        if is_solvable(candidate, goal):
            belief.add(candidate)

    return frozenset(belief)


def serialize_belief_path(belief_path: list[frozenset[State]]) -> list[list[list[int]]]:
    """Chuyển chuỗi Belief State sang JSON ổn định (sắp xếp các bàn cờ theo thứ tự cố định)."""
    return [[list(board) for board in sorted(belief)] for belief in belief_path]
