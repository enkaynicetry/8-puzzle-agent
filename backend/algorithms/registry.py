from ..puzzle import DEFAULT_ACTION_COSTS, DEFAULT_GOAL, DEFAULT_INITIAL
from .classic.astar_classic import astar_classic
from .classic.bfs_classic import bfs_classic
from .classic.dfs_classic import dfs_classic
from .classic.dls_classic import dls_classic
from .classic.gbfs_classic import gbfs_classic
from .classic.hill_climbing_classic import hill_climbing_classic
from .classic.ids_classic import ids_classic
from .classic.rbfs_classic import rbfs_classic
from .classic.sa_classic import simulated_annealing_classic
from .classic.ucs_classic import ucs_classic
from .optimized.astar import astar
from .optimized.bfs import bfs
from .optimized.dfs import dfs
from .optimized.dls import dls
from .optimized.gbfs import gbfs
from .optimized.hill_climbing import hill_climbing
from .optimized.ids import ids
from .optimized.rbfs import rbfs
from .optimized.sa import simulated_annealing
from .optimized.ucs import ucs

# Registry Pattern (Open/Closed Principle) hỗ trợ song song 2 phiên bản:
# - "optimized": bản nâng cấp (deque O(1), visited set O(1), heapq O(log N) + Lazy Deletion)
# - "classic":   bản nguyên mẫu theo đúng cấu trúc bài thực hành trên lớp (Problem, list, sort, quét frontier)
ALGORITHMS = {
    "bfs": {
        "id": "bfs",
        "base_id": "bfs",
        "name": "BFS — Breadth-First Search",
        "group": "Uninformed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": bfs,
    },
    "dfs": {
        "id": "dfs",
        "base_id": "dfs",
        "name": "DFS — Depth-First Search",
        "group": "Uninformed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": dfs,
    },
    "ucs": {
        "id": "ucs",
        "base_id": "ucs",
        "name": "UCS — Uniform Cost Search",
        "group": "Uninformed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": True,
        "solver": ucs,
    },
    "dls": {
        "id": "dls",
        "base_id": "dls",
        "name": "DLS — Depth-Limited Search",
        "group": "Uninformed Search",
        "version": "optimized",
        "needs_depth_limit": True,
        "needs_action_costs": False,
        "solver": dls,
    },
    "ids": {
        "id": "ids",
        "base_id": "ids",
        "name": "IDS — Iterative Deepening Search",
        "group": "Uninformed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": ids,
    },
    "gbfs": {
        "id": "gbfs",
        "base_id": "gbfs",
        "name": "GBFS — Greedy Best-First Search",
        "group": "Informed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": gbfs,
    },
    "astar": {
        "id": "astar",
        "base_id": "astar",
        "name": "A* — A-Star Search",
        "group": "Informed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": True,
        "solver": astar,
    },
    "rbfs": {
        "id": "rbfs",
        "base_id": "rbfs",
        "name": "RBFS — Recursive Best-First Search",
        "group": "Informed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": True,
        "solver": rbfs,
    },
    "hc": {
        "id": "hc",
        "base_id": "hc",
        "name": "Hill Climbing (Steepest-Ascent + Escape)",
        "group": "Local Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": hill_climbing,
    },
    "sa": {
        "id": "sa",
        "base_id": "sa",
        "name": "SA — Simulated Annealing",
        "group": "Local Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": simulated_annealing,
    },
    "bfs_classic": {
        "id": "bfs_classic",
        "base_id": "bfs",
        "name": "BFS — Breadth-First Search (Nguyên mẫu)",
        "group": "Uninformed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": bfs_classic,
    },
    "dfs_classic": {
        "id": "dfs_classic",
        "base_id": "dfs",
        "name": "DFS — Depth-First Search (Nguyên mẫu)",
        "group": "Uninformed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": dfs_classic,
    },
    "ucs_classic": {
        "id": "ucs_classic",
        "base_id": "ucs",
        "name": "UCS — Uniform Cost Search (Nguyên mẫu)",
        "group": "Uninformed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": True,
        "solver": ucs_classic,
    },
    "dls_classic": {
        "id": "dls_classic",
        "base_id": "dls",
        "name": "DLS — Depth-Limited Search (Nguyên mẫu)",
        "group": "Uninformed Search",
        "version": "classic",
        "needs_depth_limit": True,
        "needs_action_costs": False,
        "solver": dls_classic,
    },
    "ids_classic": {
        "id": "ids_classic",
        "base_id": "ids",
        "name": "IDS — Iterative Deepening Search (Nguyên mẫu)",
        "group": "Uninformed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": ids_classic,
    },
    "gbfs_classic": {
        "id": "gbfs_classic",
        "base_id": "gbfs",
        "name": "GBFS — Greedy Best-First Search (Nguyên mẫu)",
        "group": "Informed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": gbfs_classic,
    },
    "astar_classic": {
        "id": "astar_classic",
        "base_id": "astar",
        "name": "A* — A-Star Search (Nguyên mẫu)",
        "group": "Informed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": True,
        "solver": astar_classic,
    },
    "rbfs_classic": {
        "id": "rbfs_classic",
        "base_id": "rbfs",
        "name": "RBFS — Recursive Best-First Search (Nguyên mẫu)",
        "group": "Informed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": True,
        "solver": rbfs_classic,
    },
    "hc_classic": {
        "id": "hc_classic",
        "base_id": "hc",
        "name": "Hill Climbing (Nguyên mẫu)",
        "group": "Local Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": hill_climbing_classic,
    },
    "sa_classic": {
        "id": "sa_classic",
        "base_id": "sa",
        "name": "SA — Simulated Annealing (Nguyên mẫu)",
        "group": "Local Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "solver": simulated_annealing_classic,
    },
}


if __name__ == "__main__":
    test_cases = [
        ("Dễ (2 bước)", DEFAULT_INITIAL),
        ("Trung bình (8 bước)", (2, 3, 6, 1, 5, 8, 4, 7, 0)),
    ]

    for label, start in test_cases:
        print(f"\n=== Test: {label} (Costs: {DEFAULT_ACTION_COSTS}) ===")
        for algo_id, spec in ALGORITHMS.items():
            res = spec["solver"](start, DEFAULT_GOAL, action_costs=DEFAULT_ACTION_COSTS)
            cost_str = f"{res.cost:g}" if res.cost is not None else "—"
            print(
                f"{algo_id:12s} | solved={str(res.solved):5s} "
                f"| steps={res.steps:6d} | cost={cost_str:>6s} "
                f"| expanded={res.expanded_nodes:6d} | time={res.time_ms:7.2f} ms"
            )
