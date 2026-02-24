import asyncio
import atexit
from datetime import datetime, timedelta
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
import threading
import time

import cv2
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_admin
from app.db.models.station import Station, StationStatus
from app.db.models.user import User
from app.schemas.station import StationCreate, StationOut, StationUpdate
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/stations", tags=["stations"])

LAST_SEEN_UPDATE_INTERVAL = timedelta(seconds=30)
RTSP_SNAPSHOT_FPS = 1
RTSP_SNAPSHOT_WAIT_SECONDS = 4.0
RTSP_SNAPSHOT_STALE_SECONDS = 8.0
RTSP_SNAPSHOT_IDLE_SECONDS = 90.0
RTSP_SNAPSHOT_CLEANUP_INTERVAL_SECONDS = 20.0


class StationBatchItem(BaseModel):
    name: str
    camera_url: str


class StationBatchCreate(BaseModel):
    stations: list[StationBatchItem]
    overwrite_existing: bool = True


@dataclass
class RtspSnapshotState:
    station_id: int
    camera_url: str
    output_path: Path
    process: subprocess.Popen | None = None
    last_access_monotonic: float = 0.0


_RTSP_SNAPSHOT_DIR = Path("data/cache/rtsp_thumbnails")
_RTSP_SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
_rtsp_snapshot_states: dict[int, RtspSnapshotState] = {}
_rtsp_snapshot_lock = threading.Lock()
_last_rtsp_cleanup_monotonic = 0.0


@router.get("/", response_model=list[StationOut])
def list_stations(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> list[StationOut]:
    return db.query(Station).all()


@router.post("/", response_model=StationOut)
async def create_station(
    payload: StationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)
) -> StationOut:
    station = Station(**payload.dict())
    db.add(station)
    db.commit()
    db.refresh(station)
    await ws_manager.broadcast({"type": "station_update", "data": _station_to_dict(station)})
    return station


@router.post("/batch", response_model=list[StationOut])
async def create_stations_batch(
    payload: StationBatchCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[StationOut]:
    saved: list[Station] = []
    for item in payload.stations:
        existing = db.query(Station).filter(Station.name == item.name).first()
        if existing:
            if payload.overwrite_existing:
                existing.camera_url = item.camera_url
                saved.append(existing)
            continue

        station = Station(name=item.name, camera_url=item.camera_url)
        db.add(station)
        saved.append(station)

    db.commit()
    for station in saved:
        db.refresh(station)
        await ws_manager.broadcast(
            {"type": "station_update", "data": _station_to_dict(station)}
        )
    return saved


@router.patch("/{station_id}", response_model=StationOut)
async def update_station(
    station_id: int,
    payload: StationUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> StationOut:
    station = db.query(Station).get(station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    for key, value in payload.dict(exclude_unset=True).items():
        setattr(station, key, value)
    db.commit()
    db.refresh(station)
    await ws_manager.broadcast({"type": "station_update", "data": _station_to_dict(station)})
    return station


def _station_to_dict(station: Station) -> dict:
    status = station.status.value if hasattr(station.status, "value") else station.status
    return {
        "id": station.id,
        "name": station.name,
        "status": status,
        "camera_url": station.camera_url,
        "last_checkin_time": station.last_checkin_time.isoformat()
        if station.last_checkin_time
        else None,
        "last_seen_time": station.last_seen_time.isoformat() if station.last_seen_time else None,
    }


@router.get("/{station_id}/thumbnail")
async def station_thumbnail(
    station_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    station = db.query(Station).get(station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")

    camera_url = station.camera_url
    prior_status = station.status

    # Release DB resources before running blocking capture logic.
    db.close()

    image_bytes = await asyncio.to_thread(_capture_thumbnail_bytes, station_id, camera_url)
    if image_bytes is None:
        if prior_status != StationStatus.OFFLINE:
            station = db.query(Station).get(station_id)
            if station and station.status != StationStatus.OFFLINE:
                station.status = StationStatus.OFFLINE
                db.commit()
                db.refresh(station)
                await ws_manager.broadcast(
                    {"type": "station_update", "data": _station_to_dict(station)}
                )
        raise HTTPException(status_code=503, detail="Stream disconnected")

    station = db.query(Station).get(station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")

    now = datetime.utcnow()
    status_changed = False
    if station.status == StationStatus.OFFLINE:
        station.status = StationStatus.NORMAL
        status_changed = True

    should_persist_last_seen = (
        station.last_seen_time is None
        or now - station.last_seen_time >= LAST_SEEN_UPDATE_INTERVAL
    )

    if should_persist_last_seen or status_changed:
        station.last_seen_time = now
        if status_changed:
            db.commit()
            db.refresh(station)
            await ws_manager.broadcast(
                {"type": "station_update", "data": _station_to_dict(station)}
            )
        else:
            db.commit()

    return Response(
        content=image_bytes,
        media_type="image/jpeg",
        headers={"Cache-Control": "no-store, max-age=0"},
    )


def _capture_thumbnail_bytes(station_id: int, camera_url: str) -> bytes | None:
    lower = camera_url.lower()
    if lower.startswith("sim://"):
        return None
    if lower.startswith("rtsp://") or lower.startswith("rtsps://"):
        return _capture_rtsp_thumbnail_bytes(station_id=station_id, camera_url=camera_url)

    frame = _capture_frame_with_cv2(camera_url)
    if frame is None:
        return None
    ok, encoded = cv2.imencode(
        ".jpg",
        frame,
        [int(cv2.IMWRITE_JPEG_QUALITY), 80],
    )
    if not ok:
        return None
    return encoded.tobytes()


@lru_cache(maxsize=1)
def _find_ffmpeg_binary() -> str | None:
    candidates: list[Path] = []

    from_env = os.getenv("FFMPEG_BIN")
    if from_env:
        candidates.append(Path(from_env))

    from_path = shutil.which("ffmpeg")
    if from_path:
        candidates.append(Path(from_path))

    home = Path.home()
    candidates.extend(home.glob(".conda/envs/*/Library/bin/ffmpeg.exe"))

    for item in candidates:
        if item.exists():
            return str(item)
    return None


def _capture_rtsp_thumbnail_bytes(station_id: int, camera_url: str) -> bytes | None:
    state, stale_state = _ensure_rtsp_snapshot_state(station_id, camera_url)
    if stale_state is not None:
        _stop_rtsp_snapshot_process(stale_state)

    with _rtsp_snapshot_lock:
        process = state.process
        should_start = process is None or process.poll() is not None
        if should_start:
            state.process = None
            if not _start_rtsp_snapshot_process(state):
                return None

    deadline = time.monotonic() + RTSP_SNAPSHOT_WAIT_SECONDS
    while True:
        data = _read_recent_snapshot_bytes(
            state.output_path, max_age_seconds=RTSP_SNAPSHOT_STALE_SECONDS
        )
        if data:
            return data
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.05)


def _read_recent_snapshot_bytes(path: Path, max_age_seconds: float) -> bytes | None:
    try:
        stat = path.stat()
    except OSError:
        return None

    if time.time() - stat.st_mtime > max_age_seconds:
        return None

    try:
        data = path.read_bytes()
    except OSError:
        return None

    if len(data) < 4:
        return None
    if not (data[0] == 0xFF and data[1] == 0xD8):
        return None
    return data


def _ensure_rtsp_snapshot_state(
    station_id: int, camera_url: str
) -> tuple[RtspSnapshotState, RtspSnapshotState | None]:
    _cleanup_rtsp_snapshot_processes()

    stale_state: RtspSnapshotState | None = None
    now = time.monotonic()
    with _rtsp_snapshot_lock:
        existing = _rtsp_snapshot_states.get(station_id)
        if existing and existing.camera_url != camera_url:
            stale_state = _rtsp_snapshot_states.pop(station_id)
            existing = None

        if existing is None:
            existing = RtspSnapshotState(
                station_id=station_id,
                camera_url=camera_url,
                output_path=_RTSP_SNAPSHOT_DIR / f"station_{station_id:04d}.jpg",
            )
            _rtsp_snapshot_states[station_id] = existing

        existing.last_access_monotonic = now
        return existing, stale_state


def _rtsp_snapshot_command(ffmpeg_bin: str, camera_url: str, output_path: Path) -> list[str]:
    return [
        ffmpeg_bin,
        "-hide_banner",
        "-loglevel",
        "error",
        "-rtsp_transport",
        "tcp",
        "-i",
        camera_url,
        "-an",
        "-vf",
        f"fps={RTSP_SNAPSHOT_FPS}",
        "-q:v",
        "5",
        "-update",
        "1",
        "-y",
        str(output_path),
    ]


def _start_rtsp_snapshot_process(state: RtspSnapshotState) -> bool:
    ffmpeg_bin = _find_ffmpeg_binary()
    if not ffmpeg_bin:
        return False

    try:
        state.output_path.unlink(missing_ok=True)
    except OSError:
        pass

    command = _rtsp_snapshot_command(ffmpeg_bin, state.camera_url, state.output_path)
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        state.process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )
    except OSError:
        state.process = None
        return False
    return True


def _stop_rtsp_snapshot_process(state: RtspSnapshotState) -> None:
    process = state.process
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
    state.process = None
    try:
        state.output_path.unlink(missing_ok=True)
    except OSError:
        pass


def _cleanup_rtsp_snapshot_processes(force: bool = False) -> None:
    global _last_rtsp_cleanup_monotonic

    now = time.monotonic()
    if not force and now - _last_rtsp_cleanup_monotonic < RTSP_SNAPSHOT_CLEANUP_INTERVAL_SECONDS:
        return
    _last_rtsp_cleanup_monotonic = now

    with _rtsp_snapshot_lock:
        expired_ids = [
            station_id
            for station_id, state in _rtsp_snapshot_states.items()
            if force or now - state.last_access_monotonic > RTSP_SNAPSHOT_IDLE_SECONDS
        ]
        expired_states = [_rtsp_snapshot_states.pop(station_id) for station_id in expired_ids]

    for state in expired_states:
        _stop_rtsp_snapshot_process(state)


atexit.register(_cleanup_rtsp_snapshot_processes, force=True)


def _capture_frame_with_cv2(camera_url: str):
    params = []
    if hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC"):
        params.extend([int(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC), 1500])
    if hasattr(cv2, "CAP_PROP_READ_TIMEOUT_MSEC"):
        params.extend([int(cv2.CAP_PROP_READ_TIMEOUT_MSEC), 1500])

    cap = None
    if params:
        try:
            cap = cv2.VideoCapture(camera_url, cv2.CAP_FFMPEG, params)
        except Exception:
            cap = None
    if cap is None:
        cap = cv2.VideoCapture(camera_url, cv2.CAP_FFMPEG)
        if hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC"):
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 1500)
        if hasattr(cv2, "CAP_PROP_READ_TIMEOUT_MSEC"):
            cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 1500)

    try:
        if not cap.isOpened():
            return None
        for _ in range(15):
            ret, frame = cap.read()
            if ret and frame is not None:
                return frame
        return None
    finally:
        cap.release()
