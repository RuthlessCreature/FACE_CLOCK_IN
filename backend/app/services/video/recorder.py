import os
import subprocess
from datetime import datetime

from app.core.config import get_settings


class Recorder:
    def __init__(
        self,
        station_id: int,
        camera_url: str,
        video_storage_path: str | None = None,
        segment_seconds: int | None = None,
    ) -> None:
        settings = get_settings()
        self.station_id = station_id
        self.camera_url = camera_url
        self.video_storage_path = video_storage_path or settings.VIDEO_STORAGE_PATH
        self.segment_seconds = max(30, int(segment_seconds or 3600))
        self.process: subprocess.Popen | None = None

    def _output_dir(self) -> str:
        date_dir = datetime.utcnow().strftime("%Y-%m-%d")
        path = os.path.join(self.video_storage_path, f"station_{self.station_id}", date_dir)
        os.makedirs(path, exist_ok=True)
        return path

    def start(self) -> None:
        if self.process and self.process.poll() is None:
            return
        output_dir = self._output_dir()
        output_pattern = os.path.join(output_dir, "%Y%m%d_%H%M%S.mp4")
        cmd = [
            "ffmpeg",
            "-rtsp_transport",
            "tcp",
            "-i",
            self.camera_url,
            "-c:v",
            "copy",
            "-f",
            "segment",
            "-segment_time",
            str(self.segment_seconds),
            "-reset_timestamps",
            "1",
            "-strftime",
            "1",
            output_pattern,
        ]
        self.process = subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    def stop(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
