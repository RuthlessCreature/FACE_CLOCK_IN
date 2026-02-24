import logging
import os
import time
from datetime import datetime

import cv2

from app.core.config import get_settings
from app.db.models.station import Station, StationStatus
from app.db.session import SessionLocal
from app.services.face.embeddings import EmbeddingStore
from app.services.face.pipeline import FacePipeline
from app.services.rules.checkin_engine import CheckinEngine
from app.services.storage_config import get_or_create_storage_config
from app.services.video.recorder import Recorder

logger = logging.getLogger(__name__)


def worker_main(station_id: int) -> None:
    settings = get_settings()
    db = SessionLocal()
    station = db.query(Station).get(station_id)
    if not station:
        logger.error("Station %s not found", station_id)
        return

    storage_config = get_or_create_storage_config(db)
    video_storage_path = storage_config.video_storage_path
    snapshot_enabled = storage_config.snapshot_enabled
    segment_seconds = storage_config.segment_seconds

    embedding_store = EmbeddingStore(db)
    pipeline = FacePipeline(embedding_store)
    engine = CheckinEngine(db)
    recorder = Recorder(
        station_id,
        station.camera_url,
        video_storage_path=video_storage_path,
        segment_seconds=segment_seconds,
    )

    last_reload = time.time()

    while True:
        cap = cv2.VideoCapture(station.camera_url, cv2.CAP_FFMPEG)
        if not cap.isOpened():
            logger.warning("RTSP open failed for station %s", station_id)
            station.status = StationStatus.OFFLINE
            db.commit()
            recorder.stop()
            time.sleep(settings.STREAM_RECONNECT_SECONDS)
            continue

        recorder.start()
        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                cap.release()
                break
            frame_idx += 1
            if settings.FRAME_SKIP and frame_idx % (settings.FRAME_SKIP + 1) != 0:
                continue

            now = datetime.utcnow()
            station.last_seen_time = now
            if station.status == StationStatus.OFFLINE:
                station.status = StationStatus.NORMAL
            db.commit()

            frame = _downsample(
                frame, settings.INFERENCE_FRAME_WIDTH, settings.INFERENCE_FRAME_HEIGHT
            )

            results = pipeline.process_frame(frame, time.time())
            for result in results:
                snapshot_path = _save_snapshot(
                    frame,
                    station_id,
                    video_storage_path=video_storage_path,
                    snapshot_enabled=snapshot_enabled,
                )
                engine.process_recognition(
                    station_id=station_id,
                    user_id=result["user_id"],
                    similarity=result["similarity"],
                    snapshot_path=snapshot_path,
                )

            if time.time() - last_reload > 300:
                embedding_store.reload()
                storage_config = get_or_create_storage_config(db)
                snapshot_enabled = storage_config.snapshot_enabled
                if (
                    storage_config.video_storage_path != video_storage_path
                    or storage_config.segment_seconds != segment_seconds
                ):
                    video_storage_path = storage_config.video_storage_path
                    segment_seconds = storage_config.segment_seconds
                    recorder.stop()
                    recorder = Recorder(
                        station_id,
                        station.camera_url,
                        video_storage_path=video_storage_path,
                        segment_seconds=segment_seconds,
                    )
                    recorder.start()
                last_reload = time.time()

        recorder.stop()
        time.sleep(settings.STREAM_RECONNECT_SECONDS)


def _downsample(frame, width: int, height: int):
    h, w = frame.shape[:2]
    if w <= width and h <= height:
        return frame
    return cv2.resize(frame, (width, height))


def _save_snapshot(
    frame,
    station_id: int,
    video_storage_path: str,
    snapshot_enabled: bool,
) -> str | None:
    if not snapshot_enabled:
        return None
    base = os.path.join(video_storage_path, "snapshots", f"station_{station_id}")
    os.makedirs(base, exist_ok=True)
    filename = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f") + ".jpg"
    path = os.path.join(base, filename)
    try:
        cv2.imwrite(path, frame)
        return path
    except Exception:
        return None
