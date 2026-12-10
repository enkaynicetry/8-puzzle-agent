import heapq
import time

from ...heuristics import make_manhattan_fn
from ...puzzle import get_neighbors, is_solvable
from ..base import DEFAULT_MAX_NODES, Node, SolveResult, reconstruct_path


def gbfs(initial, goal, *, max_nodes: int = DEFAULT_MAX_NODES, **_) -> SolveResult:
    """
    Greedy Best-First Search (bản Nâng cấp):
    - Chỉ ưu tiên f(n) = h(n) (Manhattan tra cứu bảng O(1)) bằng Binary Min-Heap (`heapq` O(log N)).
    - Vì h(state) chỉ phụ thuộc duy nhất vào `state` (không phụ thuộc đường đi g), mỗi trạng thái luôn có
      cùng một giá trị h -> chỉ cần `visited = set()` O(1), không bao giờ cần cập nhật lại h trong frontier.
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
    tie_breaker = 0
    frontier: list[tuple[float, int, Node]] = [(h_fn(initial), tie_breaker, Node(initial))]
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

        _, _, node = heapq.heappop(frontier)
        expanded += 1

        for next_state, action, tile in get_neighbors(node.state):
            if next_state in visited:
                continue
            visited.add(next_state)
            child = Node(next_state, parent=node, action=action, tile=tile, depth=node.depth + 1)

            # GBFS không tìm đường tối ưu chi phí nên kiểm tra đích ngay khi sinh con là hoàn toàn hợp lệ
            if next_state == goal:
                states, moves = reconstruct_path(child)
                return SolveResult(
                    solved=True,
                    states=states,
                    moves=moves,
                    expanded_nodes=expanded,
                    max_frontier=max_frontier,
                    time_ms=(time.perf_counter() - t0) * 1000,
                    message="Thành công.",
                )

            tie_breaker += 1
            heapq.heappush(frontier, (h_fn(next_state), tie_breaker, child))

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
