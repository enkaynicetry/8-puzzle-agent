import time

from ...puzzle import is_solvable
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .bfs_classic import _actions, _result


class _AndOrProblem:
    def __init__(self, initial_state, goal_state, actions, results):
        self.initial_state = initial_state
        self.goal_state = goal_state
        self.actions = actions
        self.results = results

    def check_goal(self, state):
        return state == self.goal_state


def _slippery_results(state, action):
    """
    Môi trường bất định 8-Puzzle trượt trơn (theo Code/ComplexEnvironmentSearch/AndOr-8_puzzle.py):
    - Kết quả 1 (bình thường): trượt ô trống 1 bước theo `action`.
    - Kết quả 2 (trượt trơn): nếu vẫn trong biên bàn cờ, có thể trượt luôn 2 bước cùng hướng.
    """
    first_state, _ = _result(state, action)
    outcomes = [first_state]
    if action in _actions(first_state):
        second_state, _ = _result(first_state, action)
        outcomes.append(second_state)
    return outcomes


def _simulate_normal_branch(initial, plan):
    """Trích xuất lộ trình mô phỏng theo nhánh trượt bình thường (1 bước) để diễn hoạt trên bàn cờ 3D."""
    states = [list(initial)]
    moves = []
    cur = initial
    cur_plan = plan
    while cur_plan and cur_plan != []:
        act, subplans = cur_plan
        next_state, moved_tile = _result(cur, act)
        states.append(list(next_state))
        moves.append({"move": act, "tile": moved_tile})
        cur = next_state
        cur_plan = subplans.get(cur, [])
    return states, moves


def _format_plan_summary(initial, plan, max_lines: int = 18) -> str:
    """Biểu diễn cây kế hoạch điều kiện (AND-OR) dạng gọn để xem trực quan ngay trên Web."""
    lines: list[str] = []

    def walk(state, subplan, indent: int):
        if len(lines) >= max_lines:
            return
        pad = "  " * indent
        if subplan == []:
            lines.append(f"{pad}✦ ĐẠT ĐÍCH")
            return
        act, branches = subplan
        lines.append(f"{pad}▶ {act}")
        normal_state, _ = _result(state, act)
        for next_s, child_plan in branches.items():
            if len(lines) >= max_lines:
                return
            tag = "thường (1 ô)" if next_s == normal_state else "trượt trơn (2 ô)"
            lines.append(f"{pad}  ↳ nếu {tag}:")
            walk(next_s, child_plan, indent + 2)

    walk(initial, plan, 0)
    if len(lines) >= max_lines:
        lines.append("  ...")
    return "\n".join(lines)


def and_or_classic(
    initial,
    goal,
    *,
    depth_limit: int = 10,
    timeout_sec: float = CLASSIC_TIMEOUT_SEC,
    **_,
) -> SolveResult:
    """
    AND-OR Graph Search nguyên mẫu (theo Code/ComplexEnvironmentSearch/AndOr-8_puzzle.py):
    - Đệ quy luân phiên OR-search (chọn hành động) và AND-search (phải giải mọi kết quả trượt 1 ô & 2 ô).
    - Không sắp xếp heuristic và không ghi nhớ trạng thái thất bại, kèm van an toàn timeout.
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _AndOrProblem(initial, goal, _actions, _slippery_results)
    expanded = 0
    max_frontier = 1

    def or_search(state, path):
        nonlocal expanded, max_frontier

        if time.perf_counter() - t0 >= timeout_sec:
            return "timeout"
        if problem.check_goal(state):
            return []
        if state in path:
            return None
        if len(path) >= depth_limit:
            return None

        cur_depth = len(path) + 1
        if cur_depth > max_frontier:
            max_frontier = cur_depth

        expanded += 1
        next_path = path + [state]
        for act in problem.actions(state):
            plan = and_search(problem.results(state, act), next_path)
            if plan == "timeout":
                return "timeout"
            if plan is not None:
                return [act, plan]
        return None

    def and_search(states_list, path):
        conditional_plan = {}
        for st in states_list:
            plan = or_search(st, path)
            if plan == "timeout":
                return "timeout"
            if plan is None:
                return None
            conditional_plan[st] = plan
        return conditional_plan

    plan = or_search(problem.initial_state, [])
    elapsed_ms = (time.perf_counter() - t0) * 1000

    if plan == "timeout":
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message=f"Quá thời gian ({timeout_sec:g}s).",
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
