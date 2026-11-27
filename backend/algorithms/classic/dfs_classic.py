import time

from ...puzzle import is_solvable
from ..base import CLASSIC_TIMEOUT_SEC, MAX_UI_STEPS, SolveResult
from .bfs_classic import _Node, _Problem, _actions, _extract_solution, _result


def dfs_classic(initial, goal, *, timeout_sec: float = CLASSIC_TIMEOUT_SEC, **_) -> SolveResult:
    """
    DFS nguyên mẫu học trên lớp:
    Stack dùng list.pop(), explored = set(), kiểm tra in_frontier bằng quét tuyến tính O(N).
    Có van an toàn timeout để bảo vệ Web Server khỏi treo khi không gian tìm kiếm lớn.
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    problem = _Problem(initial, goal, _actions, _result)
    node = _Node(problem.initial_state)
    if problem.check_goal(node.state):
        return SolveResult(
            solved=True,
            states=[list(initial)],
            moves=[],
            expanded_nodes=0,
            max_frontier=1,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Đã ở trạng thái đích.",
        )

    frontier = [node]
    explored = set()
    expanded = 0
    max_frontier = 1

    while len(frontier) > 0:
        if time.perf_counter() - t0 >= timeout_sec:
            return SolveResult(
                solved=False,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Quá thời gian ({timeout_sec:g}s).",
            )

        node = frontier.pop()
        expanded += 1
        explored.add(node.state)

        for act in problem.actions(node.state):
            next_state, moved_tile = problem.result(node.state, act)
            child = _Node(next_state, parent=node, action=act, tile=moved_tile)
            in_frontier = any(f.state == child.state for f in frontier)
            if child.state not in explored and not in_frontier:
                if problem.check_goal(child.state):
                    states, moves = _extract_solution(child)
                    total_steps = len(moves)
                    truncated = total_steps > MAX_UI_STEPS
                    if truncated:
                        states = states[: MAX_UI_STEPS + 1]
                        moves = moves[:MAX_UI_STEPS]

                    return SolveResult(
                        solved=True,
                        states=states,
                        moves=moves,
                        expanded_nodes=expanded,
                        max_frontier=max_frontier,
                        time_ms=(time.perf_counter() - t0) * 1000,
                        message="Thành công.",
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
