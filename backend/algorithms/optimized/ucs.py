import heapq
import time

from ...puzzle import DEFAULT_ACTION_COSTS, get_neighbors, is_solvable, validate_action_costs
from ..base import DEFAULT_MAX_NODES, Node, SolveResult, reconstruct_path


def ucs(
    initial,
    goal,
    *,
    action_costs: dict[str, float] | None = None,
    max_nodes: int = DEFAULT_MAX_NODES,
    **_,
) -> SolveResult:
    """
    Uniform Cost Search (bản Nâng cấp — tương đương Dijkstra trên đồ thị trạng thái):
    - Dùng Binary Min-Heap (`heapq`) để đẩy/lấy nút chi phí nhỏ nhất trong O(log N) thay vì sort list O(N log N).
    - Dùng `best_cost` (dict O(1)) kết hợp kỹ thuật Lazy Deletion: khi tìm thấy đường rẻ hơn tới cùng một trạng thái,
      ta chỉ đẩy bản mới vào heap và bỏ qua bản cũ lúc pop ra -> tránh thao tác tìm/thay thế O(N) giữa hàng đợi.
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

    # Bộ đếm `tie_breaker` ngăn heapq so sánh trực tiếp 2 object Node khi hai nút có cùng path_cost
    tie_breaker = 0
    frontier: list[tuple[float, int, Node]] = [(0.0, tie_breaker, Node(initial, cost=0.0))]
    best_cost: dict[tuple[int, ...], float] = {initial: 0.0}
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

        cur_cost, _, node = heapq.heappop(frontier)

        # Lazy Deletion: bỏ qua bản sao lỗi thời trong heap nếu trước đó đã tìm được đường rẻ hơn tới node.state
        if cur_cost > best_cost[node.state]:
            continue

        # Khác với BFS, UCS BẮT BUỘC kiểm tra đích khi rút ra khỏi Priority Queue (không kiểm tra sớm lúc sinh con),
        # vì có thể còn một nhánh khác nhiều bước hơn nhưng tổng chi phí (path_cost) lại nhỏ hơn.
        if node.state == goal:
            states, moves = reconstruct_path(node)
            return SolveResult(
                solved=True,
                states=states,
                moves=moves,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                total_cost=cur_cost,
                message="Thành công.",
            )

        expanded += 1
        for next_state, action, tile in get_neighbors(node.state):
            step_c = costs[action]
            new_cost = cur_cost + step_c
            if new_cost < best_cost.get(next_state, float("inf")):
                best_cost[next_state] = new_cost
                tie_breaker += 1
                child = Node(
                    next_state,
                    parent=node,
                    action=action,
                    tile=tile,
                    depth=node.depth + 1,
                    cost=new_cost,
                    step_cost=step_c,
                )
                heapq.heappush(frontier, (new_cost, tie_breaker, child))

        if len(frontier) > max_frontier:
            max_frontier = len(frontier)

    return SolveResult(
        solved=False,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message="Không tìm thấy lời giải.",
    )
