import random

# Biểu diễn bàn cờ 3x3 bằng tuple 9 số nguyên (0 là ô trống).
# Chọn tuple thay vì tuple bất biến (immutable) -> hashable -> đưa được vào set/dict để tra cứu O(1).
DEFAULT_GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)
DEFAULT_INITIAL = (1, 2, 3, 4, 0, 6, 7, 5, 8)

DIRECTIONS = (
    (-1, 0, "UP"),
    (1, 0, "DOWN"),
    (0, -1, "LEFT"),
    (0, 1, "RIGHT"),
)


def validate_state(values) -> tuple[int, ...]:
    """Chuẩn hóa sang tuple và đảm bảo trạng thái là một hoán vị hợp lệ của 0..8."""
    state = tuple(int(x) for x in values)
    if len(state) != 9 or set(state) != set(range(9)):
        raise ValueError("Trạng thái phải gồm đúng 9 số duy nhất từ 0 đến 8.")
    return state


def count_inversions(state: tuple[int, ...]) -> int:
    """Đếm số cặp nghịch thế (a đứng trước b nhưng a > b), luôn loại bỏ ô trống 0."""
    tiles = [x for x in state if x != 0]
    inversions = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    return inversions


def is_solvable(initial: tuple[int, ...], goal: tuple[int, ...]) -> bool:
    """
    Bất biến toán học của 8-Puzzle (3x3): mọi nước đi trượt ô đều giữ nguyên tính chẵn/lẻ
    của số cặp nghịch thế (trượt ngang không đổi thứ tự; trượt dọc đổi vị trí qua 2 ô -> ±2 hoặc 0).
    So sánh parity giữa initial và goal giúp kiểm tra chính xác cho MỌI Goal State tùy chỉnh trong O(1).
    """
    return (count_inversions(initial) % 2) == (count_inversions(goal) % 2)


def get_neighbors(state: tuple[int, ...]):
    """Sinh danh sách (next_state, action, moved_tile) từ vị trí ô trống hiện tại."""
    blank_idx = state.index(0)
    # Chuyển chỉ số 1 chiều (0..8) sang tọa độ 2 chiều (row, col) bằng một phép chia lấy thương & dư
    row, col = divmod(blank_idx, 3)

    neighbors = []
    for dr, dc, action in DIRECTIONS:
        new_row, new_col = row + dr, col + dc
        if 0 <= new_row < 3 and 0 <= new_col < 3:
            new_idx = new_row * 3 + new_col
            board = list(state)
            moved_tile = board[new_idx]
            board[blank_idx], board[new_idx] = moved_tile, 0
            neighbors.append((tuple(board), action, moved_tile))

    return neighbors


def generate_random_state(goal: tuple[int, ...], min_steps: int = 8, max_steps: int = 14) -> tuple[int, ...]:
    """
    Đi ngẫu nhiên ngược từ Goal thay vì xáo trộn bừa 9 số:
    - Luôn đảm bảo 100% tồn tại lời giải (không dính 50% trường hợp vô nghiệm).
    - Khống chế độ sâu trong tầm 8..14 bước để tìm kiếm mù (BFS/DFS) chạy mượt khi demo.
    """
    steps = random.randint(min_steps, max_steps)
    state = goal
    prev_state = None

    for _ in range(steps):
        # Loại bỏ trạng thái ngay trước đó để tránh hiện tượng bước tới rồi giật lùi vô ích
        candidates = [ns for ns, _, _ in get_neighbors(state) if ns != prev_state]
        prev_state = state
        state = random.choice(candidates)

    if state == goal:
        state = get_neighbors(state)[0][0]
    return state


def generate_random_goal() -> tuple[int, ...]:
    """Sinh một Goal State ngẫu nhiên bất kỳ (mọi hoán vị 0..8 đều hợp lệ làm đích)."""
    nums = list(range(9))
    random.shuffle(nums)
    return tuple(nums)


def print_board(state: tuple[int, ...]) -> None:
    for r in range(0, 9, 3):
        row = ["_" if x == 0 else str(x) for x in state[r : r + 3]]
        print(" ".join(row))
    print("-" * 5)


if __name__ == "__main__":
    solvable_board = (1, 2, 3, 4, 0, 6, 7, 5, 8)
    unsolvable_board = (1, 2, 3, 4, 5, 6, 8, 7, 0)
    print("Solvable check (expected True, False):", is_solvable(solvable_board, DEFAULT_GOAL), is_solvable(unsolvable_board, DEFAULT_GOAL))

    custom_goal = generate_random_goal()
    rand_initial = generate_random_state(custom_goal)
    print("\nGoal ngẫu nhiên:")
    print_board(custom_goal)
    print("Initial ngẫu nhiên:")
    print_board(rand_initial)
    print("Đảm bảo có nghiệm:", is_solvable(rand_initial, custom_goal))
