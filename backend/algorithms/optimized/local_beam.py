import heapq
import time

from ...heuristics import make_manhattan_fn
from ...puzzle import get_neighbors, is_solvable
from ..base import DEFAULT_MAX_NODES, Node, SolveResult, reconstruct_path


def local_beam(
    initial,
    goal,
    *,
    beam_width: int = 5,
    max_nodes: int = DEFAULT_MAX_NODES,
    **_,
) -> SolveResult:
    """
    Local Beam Search (bản Nâng cấp):
    - Dùng bảng tra Manhattan O(1) + tập `visited` toàn cục O(1) để loại bỏ hoàn toàn hiện tượng
      dao động lặp vòng giữa 2 thế hệ liên tiếp ở bản Nguyên mẫu.
    - Dùng `heapq.nsmallest(k, ...)` chọn k nút tốt nhất kết hợp Early Goal Test và Node(__slots__).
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
    root = Node(initial, depth=0)
    beam = [root]
    visited = {initial}
    expanded = 0
    max_frontier = 1
    best_overall = root
    best_overall_h = h_fn(initial)
    tie_breaker = 0

    while beam:
        if expanded >= max_nodes:
            states, moves = reconstruct_path(best_overall)
            return SolveResult(
                solved=False,
                states=states,
                moves=moves,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Vượt giới hạn an toàn {max_nodes:,} nodes.",
            )

        candidates: list[tuple[float, int, Node]] = []
        for node in beam:
            expanded += 1
            for next_state, action, tile in get_neighbors(node.state):
                if next_state in visited:
                    continue
                visited.add(next_state)
                child = Node(next_state, parent=node, action=action, tile=tile, depth=node.depth + 1)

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

                nh = h_fn(next_state)
                tie_breaker += 1
                candidates.append((nh, tie_breaker, child))

        if not candidates:
            break

        top_k = heapq.nsmallest(beam_width, candidates, key=lambda item: (item[0], item[1]))
        beam = [item[2] for item in top_k]
        if len(beam) > max_frontier:
            max_frontier = len(beam)

        if top_k[0][0] < best_overall_h:
            best_overall_h = top_k[0][0]
            best_overall = top_k[0][2]

    states, moves = reconstruct_path(best_overall)
    return SolveResult(
        solved=False,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message=f"Chùm tia cụt đường (k = {beam_width}, h = {int(best_overall_h)}).",
    )
