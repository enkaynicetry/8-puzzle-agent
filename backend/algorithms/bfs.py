from collections import deque
import time

from ..puzzle import get_neighbors, is_solvable
from .base import DEFAULT_MAX_NODES, Node, SolveResult, reconstruct_path


def bfs(initial, goal, *, max_nodes: int = DEFAULT_MAX_NODES, **_) -> SolveResult:
    """
    Breadth-First Search tối ưu cho 8-Puzzle:
    - Mở rộng theo từng lớp độ sâu -> đảm bảo tìm được đường đi ngắn nhất (khi mỗi bước chi phí = 1).
    - Tham số `**_` cho phép nhận chữ ký gọi chung từ FastAPI mà không lỗi khi có tham số thừa (như depth_limit).
    """
    # perf_counter() đo thời gian thực thi chính xác mức micro-giây và không bị lệch khi đồng hồ hệ thống đổi
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Initial và Goal khác tính chẵn/lẻ cặp nghịch thế nên vô nghiệm.",
        )

    if initial == goal:
        return SolveResult(
            solved=True,
            states=[list(initial)],
            moves=[],
            expanded_nodes=0,
            max_frontier=1,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái ban đầu đã trùng với Goal.",
        )

    # Dùng deque thay vì list để popleft() đạt O(1) thay vì O(N) khi dịch mảng
    frontier = deque([Node(initial)])
    # Đánh dấu visited NGAY khi sinh nút con giúp kiểm tra trùng lặp O(1) thay vì quét tuyến tính frontier O(N)
    visited = {initial}
    expanded = 0
    max_frontier = 1

    while frontier:
        if expanded >= max_nodes:
            return SolveResult(
                solved=False,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Vượt giới hạn an toàn {max_nodes:,} nodes.",
            )

        node = frontier.popleft()
        expanded += 1

        for next_state, action, tile in get_neighbors(node.state):
            if next_state in visited:
                continue
            visited.add(next_state)
            child = Node(next_state, parent=node, action=action, tile=tile, depth=node.depth + 1)

            # Early goal test: dừng ngay khi phát hiện đích ở lớp kế tiếp thay vì đợi duyệt hết lớp hiện tại
            if next_state == goal:
                states, moves = reconstruct_path(child)
                return SolveResult(
                    solved=True,
                    states=states,
                    moves=moves,
                    expanded_nodes=expanded,
                    max_frontier=max_frontier,
                    time_ms=(time.perf_counter() - t0) * 1000,
                    message="BFS tìm thấy lời giải ngắn nhất (tối ưu).",
                )

            frontier.append(child)

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
