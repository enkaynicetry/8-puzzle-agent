import time
from ...puzzle import is_solvable
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .bfs_classic import _Node, _Problem, _actions, _extract_solution, _result

def dls_classic(initial, goal,*,depth_limit: int = 10, timeout_sec: float = CLASSIC_TIMEOUT_SEC, **_,) -> SolveResult:
    t0 = time.perf_counter()
    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False, 
            time_ms=(time.perf_counter() - t0)*1000,
            message="Trạng thái vô nghiệm.",
            )

    problem = _Problem(initial, goal, _actions, _result)
    expanded = 0
    max_frontier = 1

    def recursive_dls(node: _Node, limit: int):
        nonlocal expanded, max_frontier

        if time.perf_counter() - t0 >= timeout_sec: return "timeout"

        current_depth = depth_limit - limit + 1
        if current_depth > max_frontier: max_frontier = current_depth

        if problem.check_goal(node.state): return _extract_solution(node)
        if limit == 0: return "cutoff"

        expanded += 1
        cutoff_occurred = False
        for act in problem.actions(node.state):
            next_state, move_title = problem.result(node.state, act)
            child = _Node(next_state, parent=node, action=act, tile=move_title)
            search_result = recursive_dls(child, limit-1)

            if search_result == "timeout": return "timeout"
            if search_result == "cutoff": cutoff_occurred = True
            elif search_result != "failure": return search_result

        return "cutoff" if cutoff_occurred else "failure"
    result = recursive_dls(_Node(problem.initial_state), depth_limit)
    elapsed_ms = (time.perf_counter()-t0)*1000

    if result == "timeout":
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message=f"Quá thời gian ({timeout_sec:g}s)"
        )
    if result == "cutoff":
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message=f"Cutoff (không tìm thấy với độ sâu {depth_limit})"
        )
    if result == "failure":
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message="Không tìm thấy lời giải"
        )

    states, moves = result
    return SolveResult(
        solved=True,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=elapsed_ms,
        message="Thành công"
    )