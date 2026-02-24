# 24-Channel RTSP Test & Deployment SOP

## 1. Goal

Build a repeatable local test setup with:
- 24 synthetic video files (`testVideo/channel_01.mp4` ... `channel_24.mp4`)
- 24 RTSP channels
- Monitor page showing live thumbnails per station
- Disconnected stream shown as disconnected

## 2. Prerequisites

- Backend + Frontend can run locally (`docs/local_run.md`)
- Python virtual env prepared (`.venv`)
- `ffmpeg` executable available (used by RTSP publisher and backend thumbnail capture)
  - Auto-detected from PATH/conda, or set `FFMPEG_BIN`
- `mediamtx.exe` available at `tools/mediamtx/mediamtx.exe` (or pass `--mediamtx-bin`)

## 3. Generate 24 test videos

```powershell
.\.venv\Scripts\python .\scripts\generate_test_videos.py --count 24 --output-dir testVideo
```

Expected result:
- `testVideo/channel_01.mp4` ... `testVideo/channel_24.mp4`

## 4. Start services

Start backend and frontend first:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_local.ps1 -SkipInstall
```

URLs:
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000/api/v1`

## 5. Run RTSP 24-channel controller

```powershell
.\.venv\Scripts\python .\backend\scripts\rtsp_24_controller.py --auto-start
```

What it does:
- Starts MediaMTX on `rtsp://127.0.0.1:8554`
- Uses FFmpeg to publish each selected channel to:
  - `rtsp://127.0.0.1:8554/cam01` ... `cam24`
- Publisher enforces short GOP (`-g 8`) so thumbnails appear quickly
- Auto writes/updates 24 station URLs in backend (`RTSP-01` ... `RTSP-24`)
- Provides Start/Stop per channel and Start All / Stop All buttons

## 6. Verify Monitor behavior

1) Open Frontend `http://localhost:5173`
2) Login in Admin once (`admin/admin123`)
3) Open Monitor tab
4) Start channels in controller:
   - Thumbnail should appear for started channels
   - Status should move to online/normal
5) Stop channel:
   - Thumbnail becomes disconnected
   - Status shows offline/disconnected

## 7. Check-only command

Use this to verify tool/video readiness without opening UI:

```powershell
.\.venv\Scripts\python .\backend\scripts\rtsp_24_controller.py --check-only
```

## 8. Deployment checklist (factory/lab)

1) **RTSP server host**
   - Deploy MediaMTX as service
   - Open RTSP port (`8554`) in firewall

2) **Publisher host**
   - Ensure FFmpeg installed
   - Ensure source videos/cameras reachable

3) **Backend host**
   - Update station camera URLs to actual RTSP endpoints
   - Confirm backend can reach RTSP host network

4) **Frontend host**
   - Validate Monitor thumbnails and disconnect indicators

5) **Retention/storage**
   - Configure storage via Admin > Storage Config
   - Validate disk capacity vs retention days

## 9. Troubleshooting

- `ffmpeg not found`
  - Pass `--ffmpeg-bin C:\path\to\ffmpeg.exe`
  - Or set env `FFMPEG_BIN`

- `mediamtx not found`
  - Place binary at `tools/mediamtx/mediamtx.exe`
  - Or pass `--mediamtx-bin C:\path\to\mediamtx.exe`

- Monitor empty
  - Ensure Admin login done at least once
  - Ensure stations are configured
  - Confirm channels started in controller

- Thumbnails disconnected
  - Verify RTSP URL reachable from backend host
  - Check channel publisher process still running
