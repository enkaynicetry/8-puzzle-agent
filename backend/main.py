from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .algorithms.registry import ALGORITHMS
from .belief import (
    DEFAULT_PARTIAL_PERCEPT,
    create_initial_belief,
    parse_partial_percept,
    serialize_belief_path,
)
from .puzzle import (
    DEFAULT_ACTION_COSTS,
    DEFAULT_GOAL,
    generate_random_goal,
    generate_random_state,
    is_solvable,
    validate_action_costs,
    validate_state,
)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="8-Puzzle Autoplay API",
    version="1.3.0",
    description="Backend FastAPI cho hệ thống Agent giải 8-Puzzle (Uninformed, Informed, Local & Complex Environment).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SolveRequest(BaseModel):
    initial_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[2, 3, 6, 1, 5, 8, 4, 7, 0]])
    goal_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[1, 2, 3, 4, 5, 6, 7, 8, 0]])
    algorithm: str = Field(default="bfs", examples=["ucs"])
    depth_limit: int = Field(default=10, ge=0, le=60)
    beam_width: int = Field(default=5, ge=1, le=50)
    action_costs: dict[str, float] | None = Field(default=None, examples=[DEFAULT_ACTION_COSTS])
    partial_percept: list[int | str] | None = Field(default=None, examples=[DEFAULT_PARTIAL_PERCEPT])


class BenchmarkRequest(BaseModel):
    initial_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[2, 3, 6, 1, 5, 8, 4, 7, 0]])
    goal_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[1, 2, 3, 4, 5, 6, 7, 8, 0]])
    version: Literal["optimized", "classic", "all"] = "optimized"
    depth_limit: int = Field(default=10, ge=0, le=60)
    beam_width: int = Field(default=5, ge=1, le=50)
    action_costs: dict[str, float] | None = Field(default=None, examples=[DEFAULT_ACTION_COSTS])
    partial_percept: list[int | str] | None = Field(default=None, examples=[DEFAULT_PARTIAL_PERCEPT])


class RandomRequest(BaseModel):
    mode: Literal["initial_only", "both"] = "initial_only"
    goal_state: list[int] | None = None


class BeliefPreviewRequest(BaseModel):
    partial_percept: list[int | str] = Field(..., min_length=9, max_length=9)
    goal_state: list[int] = Field(..., min_length=9, max_length=9)


@app.get("/api/health")
def health():
    return {"status": "ok", "algorithms_count": len(ALGORITHMS)}


@app.get("/api/algorithms")
def get_algorithms():
    """Chỉ trả metadata sang Frontend; không serialize hàm `solver` vì Python function không chuyển sang JSON được."""
    items = [
        {
            "id": spec["id"],
            "base_id": spec["base_id"],
            "name": spec["name"],
            "group": spec["group"],
            "version": spec["version"],
            "needs_depth_limit": spec.get("needs_depth_limit", False),
            "needs_action_costs": spec.get("needs_action_costs", False),
            "needs_beam_width": spec.get("needs_beam_width", False),
            "needs_belief_percept": spec.get("needs_belief_percept", False),
        }
        for spec in ALGORITHMS.values()
    ]
    return {
        "algorithms": items,
        "default_action_costs": DEFAULT_ACTION_COSTS,
        "default_partial_percept": DEFAULT_PARTIAL_PERCEPT,
    }


@app.post("/api/belief-preview")
def preview_belief(req: BeliefPreviewRequest):
    """Sinh trước tập Belief State ban đầu từ quan sát có dấu '?' để sân khấu đa bàn cờ hiển thị ngay."""
    try:
        goal = validate_state(req.goal_state)
        percept = parse_partial_percept(req.partial_percept)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err

    initial_belief = create_initial_belief(percept, goal)
    boards = serialize_belief_path([initial_belief])[0] if initial_belief else []
    return {
        "count": len(boards),
        "boards": boards,
    }


@app.post("/api/random")
def create_random(req: RandomRequest):
    if req.mode == "both":
        goal = generate_random_goal()
    else:
        try:
            goal = validate_state(req.goal_state) if req.goal_state else DEFAULT_GOAL
        except ValueError as err:
            raise HTTPException(status_code=400, detail=str(err)) from err

    initial = generate_random_state(goal)
    return {
        "initial_state": list(initial),
        "goal_state": list(goal),
        "solvable": True,
    }


@app.post("/api/solve")
def solve_puzzle(req: SolveRequest):
    try:
        initial = validate_state(req.initial_state)
        goal = validate_state(req.goal_state)
        costs = validate_action_costs(req.action_costs)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err

    if req.algorithm not in ALGORITHMS:
        raise HTTPException(
            status_code=400,
            detail=f"Thuật toán '{req.algorithm}' chưa được đăng ký.",
        )

    spec = ALGORITHMS[req.algorithm]
    try:
        percept = parse_partial_percept(req.partial_percept) if spec.get("needs_belief_percept") else None
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err

    res = spec["solver"](
        initial,
        goal,
        depth_limit=req.depth_limit,
        beam_width=req.beam_width,
        action_costs=costs,
        partial_percept=percept,
    )

    solvable_flag = (
        bool(res.belief_states and len(res.belief_states[0]) > 0)
        if spec.get("needs_belief_percept")
        else is_solvable(initial, goal)
    )

    return {
        "algorithm": spec["id"],
        "algorithm_name": spec["name"],
        "version": spec["version"],
        "solvable": solvable_flag,
        "solved": res.solved,
        "steps": res.steps,
        "total_cost": res.cost,
        "path_truncated": res.path_truncated,
        "conditional_plan": res.conditional_plan,
        "belief_states": res.belief_states,
        "states": res.states,
        "moves": res.moves,
        "expanded_nodes": res.expanded_nodes,
        "max_frontier": res.max_frontier,
        "time_ms": round(res.time_ms, 3),
        "message": res.message,
    }


@app.post("/api/benchmark")
def benchmark_all(req: BenchmarkRequest):
    try:
        initial = validate_state(req.initial_state)
        goal = validate_state(req.goal_state)
        costs = validate_action_costs(req.action_costs)
        percept = parse_partial_percept(req.partial_percept)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err

    if not is_solvable(initial, goal):
        return {
            "solvable": False,
            "results": [],
            "message": "Trạng thái hiện tại vô nghiệm — không thể chạy so sánh.",
        }

    results = []
    for spec in ALGORITHMS.values():
        if req.version != "all" and spec["version"] != req.version:
            continue
        res = spec["solver"](
            initial,
            goal,
            depth_limit=req.depth_limit,
            beam_width=req.beam_width,
            action_costs=costs,
            partial_percept=percept,
        )
        results.append(
            {
                "id": spec["id"],
                "name": spec["name"],
                "version": spec["version"],
                "solved": res.solved,
                "steps": res.steps if res.solved else None,
                "total_cost": res.cost,
                "expanded_nodes": res.expanded_nodes,
                "max_frontier": res.max_frontier,
                "time_ms": round(res.time_ms, 3),
                "message": res.message,
            }
        )

    return {"solvable": True, "results": results}


# Luôn đặt mount("/") ở cuối cùng: FastAPI khớp route theo thứ tự đăng ký,
# nếu đặt lên trên các /api/... thì StaticFiles sẽ chắn mất toàn bộ request API (404).
if (FRONTEND_DIR / "index.html").exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
