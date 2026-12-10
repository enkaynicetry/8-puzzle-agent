import time

from ...puzzle import is_solvable
from ..base import DEFAULT_MAX_NODES, SolveResult
from .dls import dls

# Số Thượng Đế (God's Number) của 8-Puzzle là 31: mọi trạng thái có nghiệm đều giải tối ưu trong <= 31 bước.
MAX_8PUZZLE_OPTIMAL_DEPTH = 31


def ids(initial, goal, *, max_nodes: int = DEFAULT_MAX_NODES, **_) -> SolveResult:
    """
    Iterative Deepening Search (bản Nâng cấp):
    - Kết hợp tính tối ưu của BFS (luôn tìm đường ngắn nhất vì tăng dần limit 0, 1, 2, ...)
      và bộ nhớ tuyến tính O(b*d) của DFS nhờ tái sử dụng `optimized/dls` có cắt tỉa `best_depth`.
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    total_expanded = 0
    max_frontier = 1

    for depth in range(MAX_8PUZZLE_OPTIMAL_DEPTH + 1):
        remaining_nodes = max_nodes - total_expanded
        if remaining_nodes <= 0:
            return SolveResult(
                solved=False,
                expanded_nodes=total_expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Vượt giới hạn an toàn {max_nodes:,} nodes.",
            )

        res = dls(initial, goal, depth_limit=depth, max_nodes=remaining_nodes)
        total_expanded += res.expanded_nodes
        if res.max_frontier > max_frontier:
            max_frontier = res.max_frontier

        if res.solved:
            return SolveResult(
                solved=True,
                states=res.states,
                moves=res.moves,
                expanded_nodes=total_expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message="Thành công.",
            )

        if not res.message.startswith("Cutoff"):
            return SolveResult(
                solved=False,
                expanded_nodes=total_expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=res.message,
            )

    return SolveResult(
        solved=False,
        expanded_nodes=total_expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
