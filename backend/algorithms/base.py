from dataclasses import dataclass, field

# Không gian khả giải của 8-Puzzle có đúng 9!/2 = 181,440 trạng thái -> ngưỡng 200,000 đảm bảo Graph-Search luôn hoàn chỉnh.
DEFAULT_MAX_NODES = 200_000
MAX_UI_STEPS = 300
# Giới hạn thời gian cho bản Nguyên mẫu (Classic) để độ phức tạp O(V²) / O(V² log V) không làm treo Web Server.
CLASSIC_TIMEOUT_SEC = 5.0


class Node:
    """Dùng __slots__ để bỏ __dict__ mặc định trên mỗi nút, tiết kiệm ~40-50% RAM khi frontier lớn."""
    __slots__ = ("state", "parent", "action", "tile", "depth", "cost", "step_cost")

    def __init__(
        self,
        state,
        parent=None,
        action=None,
        tile=None,
        depth=0,
        cost: float = 0.0,
        step_cost: float | None = None,
    ):
        self.state = state
        self.parent = parent
        self.action = action
        self.tile = tile
        self.depth = depth
        self.cost = cost
        self.step_cost = step_cost


@dataclass
class SolveResult:
    """
    Hợp đồng dữ liệu (Data Contract) thống nhất cho mọi thuật toán (cả bản Nâng cấp lẫn bản Nguyên mẫu).
    Dùng field(default_factory=list) thay vì = [] để mỗi instance có list riêng, tránh lỗi dùng chung tham chiếu.
    """
    solved: bool
    states: list[list[int]] = field(default_factory=list)
    moves: list[dict] = field(default_factory=list)
    expanded_nodes: int = 0
    max_frontier: int = 0
    time_ms: float = 0.0
    message: str = ""
    total_steps: int | None = None
    total_cost: float | None = None
    path_truncated: bool = False
    conditional_plan: str | None = None
    belief_states: list[list[list[int]]] | None = None

    @property
    def steps(self) -> int:
        # Ưu tiên total_steps để luôn phản ánh đúng độ dài lời giải thật kể cả khi danh sách states/moves bị cắt gọn cho UI
        return self.total_steps if self.total_steps is not None else len(self.moves)

    @property
    def cost(self) -> float | None:
        if not self.solved:
            return None
        return self.total_cost if self.total_cost is not None else float(self.steps)


def reconstruct_path(node: Node) -> tuple[list[list[int]], list[dict]]:
    states = []
    moves = []
    cur = node
    while cur is not None:
        states.append(list(cur.state))
        if cur.action is not None:
            move_info = {"move": cur.action, "tile": cur.tile}
            if cur.step_cost is not None:
                move_info["cost"] = cur.step_cost
            moves.append(move_info)
        cur = cur.parent
    states.reverse()
    moves.reverse()
    return states, moves
