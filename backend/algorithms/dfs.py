import time

from ..puzzle import get_neighbors, is_solvable
from .base import DEFAULT_MAX_NODES, MAX_UI_STEPS, Node, SolveResult, reconstruct_path


def dfs(initial, goal, *, max_nodes: int = DEFAULT_MAX_NODES, **_) -> SolveResult:
    """
    Depth-First Search thuần (Graph-Search DFS — KHÔNG giới hạn độ sâu):
    - Dùng Stack (LIFO, list.pop() O(1)) đi sâu hết một nhánh trước khi quay lui.
    - Dùng tập `visited` toàn cục O(1) thay vì quét tuyến tính frontier O(N) để vừa tránh chu trình,
      vừa đảm bảo hoàn chỉnh trên không gian trạng thái hữu hạn của 8-Puzzle.
    - Dùng vòng lặp tường minh thay vì đệ quy để không gặp RecursionError khi độ sâu lên hàng chục nghìn bước.
    """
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

    frontier = [Node(initial)]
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

        node = frontier.pop()
        expanded += 1

        for next_state, action, tile in get_neighbors(node.state):
            if next_state in visited:
                continue
            visited.add(next_state)
            child = Node(next_state, parent=node, action=action, tile=tile, depth=node.depth + 1)

            if next_state == goal:
                states, moves = reconstruct_path(child)
                total_steps = len(moves)
                truncated = total_steps > MAX_UI_STEPS

                # Giữ nguyên số bước thật (total_steps) để đánh giá công bằng, nhưng chỉ gửi tối đa MAX_UI_STEPS
                # sang trình duyệt tránh đơ DOM khi đường đi DFS dài hàng chục nghìn bước.
                if truncated:
                    states = states[: MAX_UI_STEPS + 1]
                    moves = moves[:MAX_UI_STEPS]
                    msg = (
                        f"DFS tìm thấy lời giải dài {total_steps:,} bước "
                        f"(hiển thị {MAX_UI_STEPS} bước đầu để tránh lag — đặc trưng không tối ưu của DFS)."
                    )
                else:
                    msg = f"DFS tìm thấy lời giải gồm {total_steps:,} bước (không đảm bảo ngắn nhất)."

                return SolveResult(
                    solved=True,
                    states=states,
                    moves=moves,
                    expanded_nodes=expanded,
                    max_frontier=max_frontier,
                    time_ms=(time.perf_counter() - t0) * 1000,
                    message=msg,
                    total_steps=total_steps,
                    path_truncated=truncated,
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
