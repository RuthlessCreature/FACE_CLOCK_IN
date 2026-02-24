# Local Run (No Docker)

## Requirements
- Python 3.10 / 3.11 / 3.12
- Node.js 18+

If your current Python is 3.13, create a 3.10 env first:

```powershell
conda create -n faceclock python=3.10 -y
conda activate faceclock
```

## One-command start

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_local.ps1
```

## Manual start (two terminals)

```powershell
# Terminal 1 - backend
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.local.txt

$env:PYTHONPATH = "$PWD/backend"
$env:SQLALCHEMY_DATABASE_URI = "sqlite:///./data/sqlite/faceclock.db"
$env:VIDEO_STORAGE_PATH = "./data/video"

.\.venv\Scripts\python backend/scripts/init_db.py
.\.venv\Scripts\python backend/scripts/seed_admin.py
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
```

```powershell
# Terminal 2 - frontend
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

## URLs
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000/api/v1`
- Default admin: `admin / admin123`

## 12-channel simulator panel

After backend and frontend are up:

```powershell
.\.venv\Scripts\python .\backend\scripts\sim_controller.py
```

The panel creates 12 simulation stations and provides:
- Start/Stop per channel
- Flash Face per channel (writes a simulated check-in)
- Connectivity check: `.\.venv\Scripts\python .\backend\scripts\sim_controller.py --check-only`

Tip: In the web UI, login once on the Admin page (`admin / admin123`) so Monitor can load stations.

## Admin page capabilities

The Admin page now supports:
- Personnel entry (single + batch)
- Face enrollment binding (image upload)
- RTSP station setup (single + batch + N-channel generation with `{n}` / `{nn}`)
- Storage config (`video_storage_path`, `video_retention_days`, `segment_seconds`, `snapshot_enabled`)

## 24-channel RTSP test package

Use this flow when you need 24 synthetic channels with visual thumbnails on Monitor:

1) Generate sample videos:

```powershell
.\.venv\Scripts\python .\scripts\generate_test_videos.py --count 24 --output-dir testVideo
```

2) Ensure `mediamtx.exe` is placed at `tools/mediamtx/mediamtx.exe`.
   If backend cannot find ffmpeg automatically, set `FFMPEG_BIN` before starting backend.

3) Run the 24-channel RTSP controller:

```powershell
.\.venv\Scripts\python .\backend\scripts\rtsp_24_controller.py --auto-start
```

It auto-configures station RTSP URLs in backend and provides Start/Stop per channel.

See `docs/rtsp_24ch_sop.md` for full SOP and deployment checklist.
