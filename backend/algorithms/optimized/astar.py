import heapq
import time

from ...heuristics import make_manhattan_fn
from ...puzzle import DEFAULT_ACTION_COSTS, get_neighbors, is_solvable, validate_action_costs
from ..base import DEFAULT_MAX_NODES, Node, SolveResult, reconstruct_path


def astar(
    initial,
    goal,
    *,
    action_costs: dict[str, float] | None = None,
    max_nodes: int = DEFAULT_MAX_NODES,
    **_,
) -> SolveResult:
    """
    A* Search (bản Nâng cấp):
    - Ưu tiên f(n) = g(n) + h(n) bằng `heapq` O(log N) + `best_g` dict O(1) + Lazy Deletion.
    - Dùng Weighted Manhattan tra cứu bảng O(1) đảm bảo admissible & consistent cho MỌI bộ action_costs > 0.
    - Tie-breaking theo `h(n)` nhỏ hơn khi hai nút bằng `f(n)` để ưu tiên nhánh gần đích hơn.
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
    h0 = h_fn(initial)
    tie_breaker = 0
    # Khóa ưu tiên (f, h, tie_breaker): khi bằng f sẽ mở nút có h nhỏ hơn (gần đích hơn) trước
    frontier: list[tuple[float, float, int, Node]] = [(h0, h0, tie_breaker, Node(initial, cost=0.0))]
    best_g: dict[tuple[int, ...], float] = {initial: 0.0}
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

        _, _, _, node = heapq.heappop(frontier)

        # Lazy Deletion: bỏ qua bản sao lỗi thời nếu đã tìm được đường đi có g(n) nhỏ hơn tới cùng trạng thái
        if node.cost > best_g[node.state]:
            continue

        # Giống UCS, A* phải kiểm tra đích khi rút khỏi Priority Queue để đảm bảo tổng chi phí g(n) là nhỏ nhất
        if node.state == goal:
            states, moves = reconstruct_path(node)
            return SolveResult(
                solved=True,
                states=states,
                moves=moves,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                total_cost=node.cost,
                message="Thành công.",
            )

        expanded += 1
        for next_state, action, tile in get_neighbors(node.state):
            step_c = costs[action]
            new_g = node.cost + step_c
            if new_g < best_g.get(next_state, float("inf")):
                best_g[next_state] = new_g
                nh = h_fn(next_state)
                tie_breaker += 1
                child = Node(
                    next_state,
                    parent=node,
                    action=action,
                    tile=tile,
                    depth=node.depth + 1,
                    cost=new_g,
                    step_cost=step_c,
                )
                heapq.heappush(frontier, (new_g + nh, nh, tie_breaker, child))

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
