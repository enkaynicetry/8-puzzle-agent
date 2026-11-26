from dataclasses import dataclass, field

# Không gian trạng thái khả giải của 8-Puzzle có đúng 9!/2 = 181,440 trạng thái.
# Đặt ngưỡng 200,000 đảm bảo Graph-Search (BFS, DFS) luôn hoàn chỉnh (complete) trên mọi đề có nghiệm.
DEFAULT_MAX_NODES = 200_000

# Giới hạn số bước trả về để diễn hoạt trên trình duyệt; giúp UI không lag khi DFS thuần tìm ra đường đi dài hàng chục nghìn bước.
MAX_UI_STEPS = 300


class Node:
    """
    Nút trên cây tìm kiếm.
    Khai báo __slots__ loại bỏ từ điển __dict__ mặc định của mỗi object Python,
    giúp giảm ~40-50% RAM khi frontier phình lên hàng chục nghìn nút.
    """
    __slots__ = ("state", "parent", "action", "tile", "depth")

    def __init__(self, state, parent=None, action=None, tile=None, depth=0):
        self.state = state
        self.parent = parent
        self.action = action
        self.tile = tile
        self.depth = depth


@dataclass
class SolveResult:
    """
    Hợp đồng dữ liệu (Data Contract) thống nhất cho mọi thuật toán AI.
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
    path_truncated: bool = False

    @property
    def steps(self) -> int:
        # Ưu tiên total_steps để luôn phản ánh đúng độ dài lời giải thật kể cả khi danh sách states/moves bị cắt gọn cho UI
        return self.total_steps if self.total_steps is not None else len(self.moves)


def reconstruct_path(node: Node) -> tuple[list[list[int]], list[dict]]:
    """Duyệt ngược chuỗi con trỏ parent đúng 1 lần để trích xuất đồng thời cả states và moves."""
    states = []
    moves = []
    cur = node
    while cur is not None:
        states.append(list(cur.state))
        if cur.action is not None:
            moves.append({"move": cur.action, "tile": cur.tile})
        cur = cur.parent
    states.reverse()
    moves.reverse()
    return states, moves
