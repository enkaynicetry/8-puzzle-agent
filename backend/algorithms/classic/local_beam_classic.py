import time

from ...heuristics import manhattan_distance
from ...puzzle import is_solvable
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .bfs_classic import _Node, _actions, _extract_solution, _result


def local_beam_classic(
    initial,
    goal,
    *,
    beam_width: int = 5,
    max_steps: int = 400,
    timeout_sec: float = CLASSIC_TIMEOUT_SEC,
    **_,
) -> SolveResult:
    """
    Local Beam Search nguyên mẫu (dựa theo Code/LocalSearch/LocalBeam-8_puzzle.py):
    - Duy trì chùm tia gồm k trạng thái tốt nhất theo value(s) = -Manhattan(s, goal).
    - Chỉ lọc trùng trong thế hệ kế tiếp (không có tập visited toàn cục) và sort toàn bộ danh sách con
      -> dễ bị dao động qua lại giữa 2 thế hệ trên đề phức tạp.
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
            message="Đã ở trạng thái đích.",
        )

    beam = [_Node(initial)]
    expanded = 0
    max_frontier = 1
    best_overall = beam[0]
    best_overall_h = manhattan_distance(initial, goal)

    for _ in range(max_steps):
        if time.perf_counter() - t0 >= timeout_sec:
            states, moves = _extract_solution(best_overall)
            return SolveResult(
                solved=False,
                states=states,
                moves=moves,
                expanded_nodes=expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Quá thời gian ({timeout_sec:g}s).",
            )

        for node in beam:
            if node.state == goal:
                states, moves = _extract_solution(node)
                return SolveResult(
                    solved=True,
                    states=states,
                    moves=moves,
                    expanded_nodes=expanded,
                    max_frontier=max_frontier,
                    time_ms=(time.perf_counter() - t0) * 1000,
                    message="Thành công.",
                )

        # Sinh toàn bộ trạng thái con của k nút trong chùm tia hiện tại và lọc trùng trong thế hệ
        unique_map: dict[tuple[int, ...], _Node] = {}
        for node in beam:
            expanded += 1
            for act in _actions(node.state):
                next_state, moved_tile = _result(node.state, act)
                if next_state not in unique_map:
                    unique_map[next_state] = _Node(next_state, parent=node, action=act, tile=moved_tile)

        if not unique_map:
            break

        successors = list(unique_map.values())
        successors.sort(key=lambda n: -manhattan_distance(n.state, goal), reverse=True)
        beam = successors[:beam_width]

        if len(beam) > max_frontier:
            max_frontier = len(beam)

        top_h = manhattan_distance(beam[0].state, goal)
        if top_h < best_overall_h:
            best_overall_h = top_h
            best_overall = beam[0]

    states, moves = _extract_solution(best_overall)
    return SolveResult(
        solved=False,
        states=states,
        moves=moves,
        expanded_nodes=expanded,
        max_frontier=max_frontier,
        time_ms=(time.perf_counter() - t0) * 1000,
        message=f"Chưa đạt đích sau {max_steps} vòng (k = {beam_width}, h = {best_overall_h}).",
    )
