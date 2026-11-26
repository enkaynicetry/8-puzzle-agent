from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .algorithms.registry import ALGORITHMS
from .puzzle import (
    DEFAULT_GOAL,
    generate_random_goal,
    generate_random_state,
    is_solvable,
    validate_state,
)

# Tính đường dẫn tuyệt đối dựa theo vị trí file main.py để chạy đúng dù mở uvicorn từ thư mục nào
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="8-Puzzle Autoplay API",
    version="1.0.0",
    description="Backend FastAPI cho hệ thống Agent giải 8-Puzzle.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SolveRequest(BaseModel):
    """Pydantic schema chặn dữ liệu sai kiểu/thiếu phần tử (HTTP 422) trước khi chạm tới lõi AI."""
    initial_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[2, 3, 6, 1, 5, 8, 4, 7, 0]])
    goal_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[1, 2, 3, 4, 5, 6, 7, 8, 0]])
    algorithm: str = Field(default="bfs", examples=["bfs"])
    depth_limit: int = Field(default=25, ge=5, le=60)


class BenchmarkRequest(BaseModel):
    initial_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[2, 3, 6, 1, 5, 8, 4, 7, 0]])
    goal_state: list[int] = Field(..., min_length=9, max_length=9, examples=[[1, 2, 3, 4, 5, 6, 7, 8, 0]])
    depth_limit: int = Field(default=25, ge=5, le=60)


class RandomRequest(BaseModel):
    mode: Literal["initial_only", "both"] = "initial_only"
    goal_state: list[int] | None = None


@app.get("/api/health")
def health():
    return {"status": "ok", "algorithms_count": len(ALGORITHMS)}


@app.get("/api/algorithms")
def get_algorithms():
    """Chỉ trả metadata sang Frontend; không serialize hàm `solver` vì Python function không chuyển sang JSON được."""
    items = [
        {
            "id": spec["id"],
            "name": spec["name"],
            "group": spec["group"],
            "needs_depth_limit": spec["needs_depth_limit"],
        }
        for spec in ALGORITHMS.values()
    ]
    return {"algorithms": items}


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
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err

    if req.algorithm not in ALGORITHMS:
        raise HTTPException(
            status_code=400,
            detail=f"Thuật toán '{req.algorithm}' chưa được đăng ký.",
        )

    spec = ALGORITHMS[req.algorithm]
    res = spec["solver"](initial, goal, depth_limit=req.depth_limit)

    return {
        "algorithm": spec["id"],
        "algorithm_name": spec["name"],
        "solvable": is_solvable(initial, goal),
        "solved": res.solved,
        "steps": res.steps,
        "path_truncated": res.path_truncated,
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
        res = spec["solver"](initial, goal, depth_limit=req.depth_limit)
        results.append(
            {
                "id": spec["id"],
                "name": spec["name"],
                "solved": res.solved,
                "steps": res.steps if res.solved else None,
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
