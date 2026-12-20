import time

from ...heuristics import make_manhattan_fn
from ...puzzle import is_solvable
from ..base import DEFAULT_MAX_NODES, SolveResult
from ..classic.and_or_classic import _format_plan_summary, _simulate_normal_branch, _slippery_results
from ..classic.bfs_classic import _actions


def _plan_height(plan) -> int:
    if plan == []:
        return 0
    _, branches = plan
    return 1 + max(_plan_height(sub) for sub in branches.values())


def and_or(
    initial,
    goal,
    *,
    depth_limit: int = 10,
    max_nodes: int = DEFAULT_MAX_NODES,
    **_,
) -> SolveResult:
    """
    AND-OR Graph Search (bản Nâng cấp cho môi trường bất định trượt trơn):
    - Sắp xếp thứ tự thử hành động tại nút OR theo heuristic Manhattan bảng tra O(1) -> tìm nhánh đúng sớm.
    - Dùng `path_set` backtracking O(1) thay cho `state in path` O(d) và copy list ở mỗi bước đệ quy.
    - Ghi nhớ kế hoạch con thành công (`plan_cache`) + trạng thái thất bại an toàn (`failed_memo`,
      chỉ lưu khi thất bại không phụ thuộc vào chu trình nhánh) giúp cắt hàng chục nghìn nhánh trùng.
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
            conditional_plan="✦ ĐẠT ĐÍCH",
            message="Đã ở trạng thái đích.",
        )

    h_fn = make_manhattan_fn(goal)
    path_set: set[tuple[int, ...]] = set()
    # failed_memo[state] = ngân sách độ sâu lớn nhất đã chứng minh vô nghiệm (không dính chu trình)
    failed_memo: dict[tuple[int, ...], int] = {}
    # plan_cache[state] = (chiều cao kế hoạch, plan) để tái sử dụng khi các nhánh AND hội tụ
    plan_cache: dict[tuple[int, ...], tuple[int, list]] = {}
    expanded = 0
    max_frontier = 1

    def or_search(state, rem_depth: int):
        """Trả về (plan | None | 'limit_exceeded', hit_cycle: bool)."""
        nonlocal expanded, max_frontier

        if expanded >= max_nodes:
            return "limit_exceeded", False
        if state == goal:
            return [], False
        if state in path_set:
            return None, True
        if rem_depth <= 0:
            return None, False

        cached = plan_cache.get(state)
        if cached is not None and cached[0] <= rem_depth:
            return cached[1], False

        if failed_memo.get(state, -1) >= rem_depth:
            return None, False

        cur_depth = depth_limit - rem_depth + 1
        if cur_depth > max_frontier:
            max_frontier = cur_depth

        expanded += 1
        path_set.add(state)
        any_cycle = False

        try:
            # Ưu tiên hành động có tổng/max heuristic các kết quả nhỏ nhất; cắt ngay nếu có nhánh chạm h > 2*rem_depth
            candidates = []
            for act in _actions(state):
                outcomes = _slippery_results(state, act)
                # Mỗi bước trượt tối đa 2 ô -> mỗi bước giảm Manhattan tối đa 2
                if any(h_fn(out) > 2 * (rem_depth - 1) for out in outcomes):
                    continue
                score = max(h_fn(out) for out in outcomes)
                candidates.append((score, len(outcomes), act, outcomes))

            candidates.sort(key=lambda item: (item[0], item[1]))

            for _, _, act, outcomes in candidates:
                plan, hit_cycle = and_search(outcomes, rem_depth - 1)
                if plan == "limit_exceeded":
                    return "limit_exceeded", False
                if plan is not None:
                    full_plan = [act, plan]
                    plan_cache[state] = (_plan_height(full_plan), full_plan)
                    return full_plan, False
                if hit_cycle:
                    any_cycle = True
        finally:
            path_set.remove(state)

        # Chỉ lưu failed_memo khi thất bại KHÔNG do đụng vòng lặp nhánh hiện tại (bảo toàn 100% tính hoàn chỉnh)
        if not any_cycle:
            failed_memo[state] = rem_depth
        return None, any_cycle

    def and_search(states_list, rem_depth: int):
        conditional_plan = {}
        for st in states_list:
            subplan, hit_cycle = or_search(st, rem_depth)
            if subplan == "limit_exceeded":
                return "limit_exceeded", False
            if subplan is None:
                return None, hit_cycle
            conditional_plan[st] = subplan
        return conditional_plan, False

    plan, _ = or_search(initial, depth_limit)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    if plan == "limit_exceeded":
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message=f"Vượt giới hạn an toàn {max_nodes:,} nodes.",
        )
    if plan is None:
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message=f"Không tìm thấy kế hoạch điều kiện (độ sâu ≤ {depth_limit}).",
        )

    states, moves = _simulate_normal_branch(initial, plan)
    return SolveResult(
        solved=True,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=elapsed_ms,
        conditional_plan=_format_plan_summary(initial, plan),
        message="Thành công.",
    )
