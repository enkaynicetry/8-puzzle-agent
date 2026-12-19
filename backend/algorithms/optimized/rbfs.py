import time

from ...heuristics import make_manhattan_fn
from ...puzzle import DEFAULT_ACTION_COSTS, get_neighbors, is_solvable, validate_action_costs
from ..base import DEFAULT_MAX_NODES, Node, SolveResult, reconstruct_path


def rbfs(
    initial,
    goal,
    *,
    action_costs: dict[str, float] | None = None,
    max_nodes: int = DEFAULT_MAX_NODES,
    **_,
) -> SolveResult:
    """
    RBFS (bản Nâng cấp):
    - Weighted Manhattan tra cứu bảng O(1) giúp heuristic chặt hơn -> giảm mạnh thrashing.
    - Một tập `path_set` backtracking (add/remove) tốn O(d) RAM: chặn chu trình trên nhánh mà vẫn giữ bộ nhớ tuyến tính O(b*d).
    - Chọn best & alternative trong O(b) có tie-breaking theo h nhỏ hơn thay vì sort lặp lại.
    """
    t0 = time.perf_counter()
    costs = validate_action_costs(action_costs or DEFAULT_ACTION_COSTS)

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
            total_cost=0.0,
            message="Đã ở trạng thái đích.",
        )

    h_fn = make_manhattan_fn(goal, costs)
    path_set = {initial}
    expanded = 0
    active_nodes = 1
    max_frontier = 1

    def rbfs_recursive(node: Node, node_f: float, f_limit: float):
        nonlocal expanded, active_nodes, max_frontier

        if expanded >= max_nodes:
            return "limit_exceeded", float("inf")

        if node.state == goal:
            return node, node_f

        expanded += 1
        # Mỗi phần tử là [backed_up_f, h, child_node] để cập nhật backed_up_f trực tiếp không cần tạo lại object
        successors = []
        for next_state, action, tile in get_neighbors(node.state):
            if next_state in path_set:
                continue
            step_c = costs[action]
            new_g = node.cost + step_c
            nh = h_fn(next_state)
            nf = max(new_g + nh, node_f)
            child = Node(
                next_state,
                parent=node,
                action=action,
                tile=tile,
                depth=node.depth + 1,
                cost=new_g,
                step_cost=step_c,
            )
            successors.append([nf, nh, child])

        if not successors:
            return None, float("inf")

        active_nodes += len(successors)
        if active_nodes > max_frontier:
            max_frontier = active_nodes

        try:
            while True:
                if expanded >= max_nodes:
                    return "limit_exceeded", float("inf")

                best_idx = 0
                for i in range(1, len(successors)):
                    if (successors[i][0], successors[i][1]) < (successors[best_idx][0], successors[best_idx][1]):
                        best_idx = i

                best = successors[best_idx]
                if best[0] > f_limit or best[0] == float("inf"):
                    return None, best[0]

                alternative = float("inf")
                for i, item in enumerate(successors):
                    if i != best_idx and item[0] < alternative:
                        alternative = item[0]

                best_node = best[2]
                path_set.add(best_node.state)
                try:
                    search_result, best[0] = rbfs_recursive(best_node, best[0], min(f_limit, alternative))
                finally:
                    path_set.remove(best_node.state)

                if search_result is not None:
                    return search_result, best[0]
        finally:
            active_nodes -= len(successors)

    root = Node(initial, cost=0.0)
    result, _ = rbfs_recursive(root, h_fn(initial), float("inf"))
    elapsed_ms = (time.perf_counter() - t0) * 1000

    if result == "limit_exceeded":
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message=f"Vượt giới hạn an toàn {max_nodes:,} nodes.",
        )
    if result is None:
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message="Không tìm thấy lời giải.",
        )

    states, moves = reconstruct_path(result)
    return SolveResult(
        solved=True,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=elapsed_ms,
        total_cost=result.cost,
        message="Thành công.",
    )
