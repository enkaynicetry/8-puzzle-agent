from ..puzzle import DEFAULT_ACTION_COSTS, DEFAULT_GOAL, DEFAULT_INITIAL
from .classic.and_or_classic import and_or_classic
from .classic.astar_classic import astar_classic
from .classic.belief_bfs_classic import belief_bfs_classic
from .classic.belief_dfs_classic import belief_dfs_classic
from .classic.bfs_classic import bfs_classic
from .classic.dfs_classic import dfs_classic
from .classic.dls_classic import dls_classic
from .classic.gbfs_classic import gbfs_classic
from .classic.hill_climbing_classic import hill_climbing_classic
from .classic.ids_classic import ids_classic
from .classic.local_beam_classic import local_beam_classic
from .classic.rbfs_classic import rbfs_classic
from .classic.sa_classic import simulated_annealing_classic
from .classic.ucs_classic import ucs_classic
from .optimized.and_or import and_or
from .optimized.astar import astar
from .optimized.belief_bfs import belief_bfs
from .optimized.belief_dfs import belief_dfs
from .optimized.bfs import bfs
from .optimized.dfs import dfs
from .optimized.dls import dls
from .optimized.gbfs import gbfs
from .optimized.hill_climbing import hill_climbing
from .optimized.ids import ids
from .optimized.local_beam import local_beam
from .optimized.rbfs import rbfs
from .optimized.sa import simulated_annealing
from .optimized.ucs import ucs

# Registry Pattern (Open/Closed Principle) hỗ trợ song song 2 phiên bản ("optimized" và "classic")
ALGORITHMS = {
    "bfs": {
        "id": "bfs",
        "base_id": "bfs",
        "name": "BFS — Breadth-First Search",
        "group": "Uninformed Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
        "solver": simulated_annealing,
    },
    "local_beam": {
        "id": "local_beam",
        "base_id": "local_beam",
        "name": "Local Beam Search",
        "group": "Local Search",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": True,
        "solver": local_beam,
    },
    "and_or": {
        "id": "and_or",
        "base_id": "and_or",
        "name": "AND-OR Graph Search (Trượt trơn)",
        "group": "Complex Environment",
        "version": "optimized",
        "needs_depth_limit": True,
        "needs_action_costs": False,
        "needs_beam_width": False,
        "needs_belief_percept": False,
        "solver": and_or,
    },
    "belief_bfs": {
        "id": "belief_bfs",
        "base_id": "belief_bfs",
        "name": "Belief-State BFS (Quan sát bán phần)",
        "group": "Complex Environment",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": False,
        "needs_belief_percept": True,
        "solver": belief_bfs,
    },
    "belief_dfs": {
        "id": "belief_dfs",
        "base_id": "belief_dfs",
        "name": "Belief-State DFS (Quan sát bán phần)",
        "group": "Complex Environment",
        "version": "optimized",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": False,
        "needs_belief_percept": True,
        "solver": belief_dfs,
    },
    "bfs_classic": {
        "id": "bfs_classic",
        "base_id": "bfs",
        "name": "BFS — Breadth-First Search (Nguyên mẫu)",
        "group": "Uninformed Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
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
        "needs_beam_width": False,
        "solver": simulated_annealing_classic,
    },
    "local_beam_classic": {
        "id": "local_beam_classic",
        "base_id": "local_beam",
        "name": "Local Beam Search (Nguyên mẫu)",
        "group": "Local Search",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": True,
        "solver": local_beam_classic,
    },
    "and_or_classic": {
        "id": "and_or_classic",
        "base_id": "and_or",
        "name": "AND-OR Graph Search (Nguyên mẫu)",
        "group": "Complex Environment",
        "version": "classic",
        "needs_depth_limit": True,
        "needs_action_costs": False,
        "needs_beam_width": False,
        "needs_belief_percept": False,
        "solver": and_or_classic,
    },
    "belief_bfs_classic": {
        "id": "belief_bfs_classic",
        "base_id": "belief_bfs",
        "name": "Belief-State BFS (Nguyên mẫu)",
        "group": "Complex Environment",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": False,
        "needs_belief_percept": True,
        "solver": belief_bfs_classic,
    },
    "belief_dfs_classic": {
        "id": "belief_dfs_classic",
        "base_id": "belief_dfs",
        "name": "Belief-State DFS (Nguyên mẫu)",
        "group": "Complex Environment",
        "version": "classic",
        "needs_depth_limit": False,
        "needs_action_costs": False,
        "needs_beam_width": False,
        "needs_belief_percept": True,
        "solver": belief_dfs_classic,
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
                f"{algo_id:18s} | solved={str(res.solved):5s} "
                f"| steps={res.steps:6d} | cost={cost_str:>6s} "
                f"| expanded={res.expanded_nodes:6d} | time={res.time_ms:7.2f} ms"
            )
