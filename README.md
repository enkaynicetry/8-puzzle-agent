# 8-Puzzle AI Agent Visualizer

Ứng dụng Web trực quan hóa tác nhân AI (Intelligent Agent) tự động giải bài toán **8-Puzzle**, xây dựng theo kiến trúc **Frontend (HTML/CSS/JS 3D) + Backend (Python FastAPI)** với thiết kế **Modular Plugin** để mở rộng dần các thuật toán tìm kiếm xuyên suốt môn Trí tuệ Nhân tạo.

---

## Cấu trúc dự án

```text
8puzzle-autoplay/
├── README.md
├── requirements.txt             # Danh sách thư viện Python cần cài
├── .gitignore                   # Bỏ qua .venv/ và __pycache__/ khi đẩy Git
├── backend/
│   ├── main.py                  # FastAPI server, Pydantic schemas, REST API & StaticFiles
│   ├── puzzle.py                # Luật chơi 8-Puzzle, kiểm tra tính giải được, sinh đề Random
│   ├── heuristics.py            # Khoảng cách Manhattan (thường & Weighted Manhattan bảng tra O(1))
│   ├── belief.py                # Lõi Belief State (Partially Observable / Sensorless 8-Puzzle)
│   └── algorithms/              # Kiến trúc Modular: 1 thuật toán = 1 file
│       ├── base.py              # Node (__slots__), SolveResult, truy vết 1 lần
│       ├── optimized/           # Phiên bản Nâng cấp (deque, visited set, heapq, best_depth)
│       │   ├── and_or.py
│       │   ├── astar.py
│       │   ├── belief_bfs.py
│       │   ├── belief_dfs.py
│       │   ├── bfs.py
│       │   ├── dfs.py
│       │   ├── dls.py
│       │   ├── gbfs.py
│       │   ├── hill_climbing.py
│       │   ├── ids.py
│       │   ├── local_beam.py
│       │   ├── rbfs.py
│       │   ├── sa.py
│       │   └── ucs.py
│       ├── classic/             # Phiên bản Nguyên mẫu theo đúng bài thực hành trên lớp
│       │   ├── and_or_classic.py
│       │   ├── astar_classic.py
│       │   ├── belief_bfs_classic.py
│       │   ├── belief_dfs_classic.py
│       │   ├── bfs_classic.py
│       │   ├── dfs_classic.py
│       │   ├── dls_classic.py
│       │   ├── gbfs_classic.py
│       │   ├── hill_climbing_classic.py
│       │   ├── ids_classic.py
│       │   ├── local_beam_classic.py
│       │   ├── rbfs_classic.py
│       │   ├── sa_classic.py
│       │   └── ucs_classic.py
│       └── registry.py          # Bảng đăng ký trung tâm ALGORITHMS (hỗ trợ 2 phiên bản)
└── frontend/
    ├── index.html               # Khung giao diện tối giản 3 cột
    ├── style.css                # Giao diện Ethereal 3D & Glassmorphism
    └── app.js                   # Gọi FastAPI (fetch), trượt ô translate3d, Playback & 3D Tilt
```

---

## Hướng dẫn cài đặt & khởi chạy

**Yêu cầu:** Máy đã cài **Python 3.10+** (khuyến nghị chạy bằng Terminal trong VS Code).

### 1. Tạo và kích hoạt môi trường ảo (khuyến nghị)

Trên **Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(Nếu PowerShell chặn chạy script, mở quyền một lần cho tài khoản hiện tại bằng: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

Trên **macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Cài đặt thư viện phụ thuộc

```powershell
pip install -r requirements.txt
```

### 3. Khởi chạy ứng dụng

```powershell
uvicorn backend.main:app --reload
```

Sau khi server khởi động thành công, mở trình duyệt tại:
- **Giao diện Web App chính:** `http://127.0.0.1:8000`
- **Trang kiểm thử API trực quan (Swagger UI):** `http://127.0.0.1:8000/docs`

*(Nhấn `Ctrl + C` trong Terminal để dừng server.)*

---
