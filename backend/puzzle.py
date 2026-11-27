import random

# Dùng tuple thay vì list vì tuple bất biến (hashable) -> đưa được vào set/dict để tra cứu O(1).
DEFAULT_GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)
DEFAULT_INITIAL = (1, 2, 3, 4, 0, 6, 7, 5, 8)

DIRECTIONS = (
    (-1, 0, "UP"),
    (1, 0, "DOWN"),
    (0, -1, "LEFT"),
    (0, 1, "RIGHT"),
)

DEFAULT_ACTION_COSTS: dict[str, float] = {
    "UP": 1.0,
    "DOWN": 1.0,
    "LEFT": 2.0,
    "RIGHT": 2.0,
}


def validate_state(values) -> tuple[int, ...]:
    state = tuple(int(x) for x in values)
    if len(state) != 9 or set(state) != set(range(9)):
        raise ValueError("Trạng thái phải gồm đúng 9 số duy nhất từ 0 đến 8.")
    return state


def validate_action_costs(costs: dict[str, float] | None) -> dict[str, float]:
    """UCS yêu cầu mọi chi phí bước đi > 0 để đảm bảo tính tối ưu và tránh chu trình âm."""
    merged = dict(DEFAULT_ACTION_COSTS)
    if costs is not None:
        for action in ("UP", "DOWN", "LEFT", "RIGHT"):
            if action in costs:
                val = float(costs[action])
                if val <= 0:
                    raise ValueError(f"Chi phí của hành động {action} phải lớn hơn 0.")
                merged[action] = val
    return merged


def count_inversions(state: tuple[int, ...]) -> int:
    tiles = [x for x in state if x != 0]
    inversions = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    return inversions


def is_solvable(initial: tuple[int, ...], goal: tuple[int, ...]) -> bool:
    """Bất biến 8-Puzzle: mọi bước trượt ô giữ nguyên tính chẵn/lẻ số cặp nghịch thế (đúng cho mọi Goal tùy chỉnh)."""
    return (count_inversions(initial) % 2) == (count_inversions(goal) % 2)


def get_neighbors(state: tuple[int, ...]):
    blank_idx = state.index(0)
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
    """Đi ngược ngẫu nhiên từ Goal để luôn đảm bảo 100% có nghiệm và độ sâu vừa tầm cho tìm kiếm mù."""
    steps = random.randint(min_steps, max_steps)
    state = goal
    prev_state = None

    for _ in range(steps):
        candidates = [ns for ns, _, _ in get_neighbors(state) if ns != prev_state]
        prev_state = state
        state = random.choice(candidates)

    if state == goal:
        state = get_neighbors(state)[0][0]
    return state


def generate_random_goal() -> tuple[int, ...]:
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
