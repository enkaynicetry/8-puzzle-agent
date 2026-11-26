from ..puzzle import DEFAULT_GOAL, DEFAULT_INITIAL
from .bfs import bfs
from .dfs import dfs

# Registry Pattern (Open/Closed Principle):
# Mở rộng thêm thuật toán mới (DLS, UCS, IDDFS, Greedy, A*, ...) bằng cách thêm file trong thư mục này
# và khai báo 1 mục tại đây — không cần sửa các câu lệnh rẽ nhánh trong FastAPI hay Frontend.
ALGORITHMS = {
    "bfs": {
        "id": "bfs",
        "name": "BFS — Breadth-First Search",
        "group": "Uninformed Search",
        "needs_depth_limit": False,
        "solver": bfs,
    },
    "dfs": {
        "id": "dfs",
        "name": "DFS — Depth-First Search",
        "group": "Uninformed Search",
        "needs_depth_limit": False,
        "solver": dfs,
    },
}


if __name__ == "__main__":
    test_cases = [
        ("Dễ (2 bước)", DEFAULT_INITIAL),
        ("Trung bình (8 bước)", (2, 3, 6, 1, 5, 8, 4, 7, 0)),
    ]

    for label, start in test_cases:
        print(f"\n=== Test: {label} ===")
        for algo_id, spec in ALGORITHMS.items():
            res = spec["solver"](start, DEFAULT_GOAL)
            print(
                f"{algo_id.upper():4s} | solved={str(res.solved):5s} "
                f"| steps={res.steps:6d} | expanded={res.expanded_nodes:6d} "
                f"| max_frontier={res.max_frontier:6d} | time={res.time_ms:6.2f} ms"
            )
