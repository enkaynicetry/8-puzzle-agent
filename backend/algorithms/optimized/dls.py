import time
from ...puzzle import get_neighbors, is_solvable
from ..base import DEFAULT_MAX_NODES, Node, SolveResult, reconstruct_path

def dls(initial, goal, *, depth_limit: int = 10, max_nodes: int = DEFAULT_MAX_NODES, **_) -> SolveResult:
    """
    Depth-Limited Search (bản Nâng cấp):
    - Duyệt bằng Stack tường minh + Node(__slots__) thay cho đệ quy (tránh RecursionError, nhẹ RAM).
    - Dùng `best_depth` dict (O(1)) thay cho visited toàn cục: chỉ cắt nhánh khi gặp lại trạng thái ở độ sâu >= trước đó.
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter()-t0)*1000,
            message="Trạng thái vô nghiệm"
        )

    if initial == goal:
        return SolveResult(
            solved=True,
            states=[list(initial)],
            moves=[],
            expanded_nodes=0,
            max_frontier=1,
            time_ms=(time.perf_counter()-t0)*1000,
            message="Đã ở trạng thái đích"
        )

    if depth_limit == 0:
        return SolveResult(
            solved=False,
            expanded_nodes=0,
            max_frontier=1,
            time_ms=(time.perf_counter()-t0)*1000,
            message="Cutoff (không tìm thấy với độ sâu 0)"
        )

    stack = [Node(initial, depth=0)]
    best_depth: dict[tuple[int,...], int] = {initial: 0}
    expanded = 0
    max_frontier = 1
    cutoff_occurred = False

    while stack:
        if expanded >= max_nodes:
            return SolveResult(
                solved=False,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Vượt giới hạn an toàn {max_nodes:,} nodes.",
            )

        node = stack.pop()

        if node.depth > best_depth[node.state]: continue
        if node.depth >= depth_limit:
            cutoff_occurred = True
            continue

        expanded += 1
        next_depth = node.depth + 1

        for next_state, action, title in reversed(get_neighbors(node.state)):
            if next_depth >= best_depth.get(next_state, float("inf")): continue
            best_depth[next_state] = next_depth
            child = Node(next_state, parent=node, action=action, tile=title, depth=next_depth)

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
            stack.append(child)

        if len(stack) > max_frontier: max_frontier = len(stack)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message=(
            f"Cutoff (không tìm thấy với độ sâu {depth_limit})."
            if cutoff_occurred
            else "Không tìm thấy lời giải."
        ),
    )