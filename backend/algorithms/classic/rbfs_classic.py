import time

from ...heuristics import manhattan_distance
from ...puzzle import DEFAULT_ACTION_COSTS, is_solvable, validate_action_costs
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .astar_classic import _AstarNode, _AstarProblem
from .bfs_classic import _actions, _result
from .ucs_classic import _extract_ucs_solution


def rbfs_classic(
    initial,
    goal,
    *,
    action_costs: dict[str, float] | None = None,
    timeout_sec: float = CLASSIC_TIMEOUT_SEC,
    **_,
) -> SolveResult:
    """RBFS nguyên mẫu (theo Code/InformedSearch/RBFS-8_puzzle.py): Manhattan thường, không chặn chu trình, kèm timeout."""
    t0 = time.perf_counter()
    costs = validate_action_costs(action_costs or DEFAULT_ACTION_COSTS)

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _AstarProblem(
        initial,
        goal,
        _actions,
        _result,
        lambda _s, act: costs[act],
        manhattan_distance,
    )
    expanded = 0
    active_nodes = 1
    max_frontier = 1

    def rbfs_recursive(node: _AstarNode, f_limit: float):
        nonlocal expanded, active_nodes, max_frontier

        if time.perf_counter() - t0 >= timeout_sec:
            return "timeout", float("inf")

        if problem.check_goal(node.state):
            return (_extract_ucs_solution(node), node.g), node.f

        expanded += 1
        successors = []
        for act in problem.actions(node.state):
            next_state, moved_tile = problem.result(node.state, act)
            step_c = problem.step_cost(node.state, act)
            child = _AstarNode(
                next_state,
                parent=node,
                action=act,
                tile=moved_tile,
                g=node.g + step_c,
                h=problem.h(next_state),
                step_cost=step_c,
            )
            child.f = max(child.g + child.h, node.f)
            successors.append(child)

        if not successors:
            return None, float("inf")

        active_nodes += len(successors)
        if active_nodes > max_frontier:
            max_frontier = active_nodes

        try:
            while True:
                if time.perf_counter() - t0 >= timeout_sec:
                    return "timeout", float("inf")

                successors.sort(key=lambda item: item.f)
                best = successors[0]
                if best.f > f_limit or best.f == float("inf"):
                    return None, best.f

                alternative = successors[1].f if len(successors) > 1 else float("inf")
                search_result, best.f = rbfs_recursive(best, min(f_limit, alternative))
                if search_result is not None:
                    return search_result, best.f
        finally:
            active_nodes -= len(successors)

    root = _AstarNode(problem.initial_state, g=0.0, h=problem.h(problem.initial_state))
    result, _ = rbfs_recursive(root, float("inf"))
    elapsed_ms = (time.perf_counter() - t0) * 1000

    if result == "timeout":
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message=f"Quá thời gian ({timeout_sec:g}s).",
        )
    if result is None:
        return SolveResult(
            solved=False,
            expanded_nodes=expanded,
            max_frontier=max_frontier,
            time_ms=elapsed_ms,
            message="Không tìm thấy lời giải.",
        )

    (states, moves), total_cost = result
    return SolveResult(
        solved=True,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=elapsed_ms,
        total_cost=total_cost,
        message="Thành công.",
    )
