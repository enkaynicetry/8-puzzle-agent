import time

from ...puzzle import is_solvable
from ..base import CLASSIC_TIMEOUT_SEC, SolveResult
from .dls_classic import dls_classic


def ids_classic(initial, goal, *, timeout_sec: float = CLASSIC_TIMEOUT_SEC, **_) -> SolveResult:
    """
    Iterative Deepening Search (bản Nguyên mẫu theo Code/UninformedSearch/IDS-8_puzzle.py):
    Gọi lặp `dls_classic` với depth = 0, 1, 2, ... cho tới khi không còn nhận "Cutoff".
    """
    t0 = time.perf_counter()

    if not is_solvable(initial, goal):
        return SolveResult(
            solved=False,
            time_ms=(time.perf_counter() - t0) * 1000,
            message="Trạng thái vô nghiệm.",
        )

    total_expanded = 0
    max_frontier = 1
    depth = 0

    while True:
        remaining = timeout_sec - (time.perf_counter() - t0)
        if remaining <= 0:
            return SolveResult(
                solved=False,
                expanded_nodes=total_expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Quá thời gian ({timeout_sec:g}s).",
            )

        res = dls_classic(initial, goal, depth_limit=depth, timeout_sec=remaining)
        total_expanded += res.expanded_nodes
        if res.max_frontier > max_frontier:
            max_frontier = res.max_frontier

        if res.solved:
            return SolveResult(
                solved=True,
                states=res.states,
                moves=res.moves,
                expanded_nodes=total_expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message="Thành công.",
            )

        if res.message.startswith("Quá thời gian"):
            return SolveResult(
                solved=False,
                expanded_nodes=total_expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=f"Quá thời gian ({timeout_sec:g}s).",
            )

        if not res.message.startswith("Cutoff"):
            return SolveResult(
                solved=False,
                expanded_nodes=total_expanded,
                max_frontier=max_frontier,
                time_ms=(time.perf_counter() - t0) * 1000,
                message=res.message,
            )

        depth += 1
