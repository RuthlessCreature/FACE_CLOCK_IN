import argparse
import os
import shutil
import subprocess
import tempfile
import time
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import messagebox

import requests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="24-channel RTSP test controller.")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--user", default="admin")
    parser.add_argument("--password", default="admin123")
    parser.add_argument("--channels", type=int, default=24)
    parser.add_argument("--video-dir", default="testVideo")
    parser.add_argument("--station-prefix", default="RTSP")
    parser.add_argument("--rtsp-host", default="127.0.0.1")
    parser.add_argument("--rtsp-port", type=int, default=8554)
    parser.add_argument("--ffmpeg-bin", default="")
    parser.add_argument("--mediamtx-bin", default="")
    parser.add_argument("--skip-backend-setup", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument(
        "--auto-start",
        action="store_true",
        help="Auto start all channel publishers after UI is ready.",
    )
    return parser.parse_args()


def find_ffmpeg(explicit_path: str) -> Path:
    candidates: list[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))

    from_env = os.getenv("FFMPEG_BIN")
    if from_env:
        candidates.append(Path(from_env))

    binary_in_path = shutil.which("ffmpeg")
    if binary_in_path:
        candidates.append(Path(binary_in_path))

    home = Path.home()
    candidates.extend(home.glob(".conda/envs/*/Library/bin/ffmpeg.exe"))

    for item in candidates:
        if item and item.exists():
            return item
    raise RuntimeError(
        "ffmpeg not found. Install ffmpeg or pass --ffmpeg-bin / set FFMPEG_BIN."
    )


def find_mediamtx(explicit_path: str) -> Path:
    candidates: list[Path] = []
    if explicit_path:
        candidates.append(Path(explicit_path))

    from_env = os.getenv("MEDIAMTX_BIN")
    if from_env:
        candidates.append(Path(from_env))

    binary_in_path = shutil.which("mediamtx")
    if binary_in_path:
        candidates.append(Path(binary_in_path))

    candidates.append(Path("tools/mediamtx/mediamtx.exe"))

    for item in candidates:
        if item and item.exists():
            return item
    raise RuntimeError(
        "mediamtx not found. Put mediamtx.exe under tools/mediamtx or pass --mediamtx-bin."
    )


def build_rtsp_url(host: str, port: int, channel: int) -> str:
    return f"rtsp://{host}:{port}/cam{channel:02d}"


@dataclass
class ChannelRuntime:
    channel: int
    video_path: Path
    rtsp_url: str
    station_id: int | None = None
    process: subprocess.Popen | None = None


class BackendApi:
    def __init__(self, api_base: str, timeout: float = 10.0) -> None:
        self.api_base = api_base.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.trust_env = False

    def login(self, user: str, password: str) -> None:
        response = self.session.post(
            f"{self.api_base}/auth/login",
            json={"employee_id": user, "password": password},
            timeout=self.timeout,
        )
        response.raise_for_status()
        token = response.json().get("access_token")
        if not token:
            raise RuntimeError("Login succeeded but access_token is missing.")
        self.session.headers.update({"Authorization": f"Bearer {token}"})

    def setup_stations(
        self,
        channels: int,
        station_prefix: str,
        rtsp_host: str,
        rtsp_port: int,
    ) -> None:
        payload = {
            "overwrite_existing": True,
            "stations": [
                {
                    "name": f"{station_prefix}-{channel:02d}",
                    "camera_url": build_rtsp_url(rtsp_host, rtsp_port, channel),
                }
                for channel in range(1, channels + 1)
            ],
        }
        response = self.session.post(
            f"{self.api_base}/stations/batch", json=payload, timeout=self.timeout
        )
        response.raise_for_status()

    def resolve_station_ids(self, station_prefix: str, channels: int) -> dict[int, int]:
        response = self.session.get(f"{self.api_base}/stations/", timeout=self.timeout)
        response.raise_for_status()
        rows = response.json()
        prefix = f"{station_prefix}-"
        mapping: dict[int, int] = {}
        for row in rows:
            name = row.get("name")
            if not isinstance(name, str) or not name.startswith(prefix):
                continue
            suffix = name[len(prefix) :]
            if not suffix.isdigit():
                continue
            channel = int(suffix)
            if 1 <= channel <= channels:
                mapping[channel] = int(row["id"])
        return mapping

    def flash_station(self, station_id: int, similarity: float = 0.95) -> None:
        response = self.session.post(
            f"{self.api_base}/sim/stations/{station_id}/flash",
            json={"similarity": similarity},
            timeout=self.timeout,
        )
        response.raise_for_status()


class RtspController:
    def __init__(
        self,
        ffmpeg_bin: Path,
        mediamtx_bin: Path,
        channels: list[ChannelRuntime],
        api: BackendApi | None,
        station_prefix: str,
        rtsp_host: str,
        rtsp_port: int,
        auto_start: bool,
    ) -> None:
        self.ffmpeg_bin = ffmpeg_bin
        self.mediamtx_bin = mediamtx_bin
        self.channels = channels
        self.api = api
        self.station_prefix = station_prefix
        self.rtsp_host = rtsp_host
        self.rtsp_port = rtsp_port
        self.auto_start = auto_start
        self.mediamtx_process: subprocess.Popen | None = None
        self.mediamtx_config_path: Path | None = None
        self.cards: dict[int, dict] = {}

        self.root = tk.Tk()
        self.root.title("24-Channel RTSP Test Controller")
        self.root.geometry("1400x900")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build_ui()

    def _build_ui(self) -> None:
        header = tk.Frame(self.root)
        header.pack(fill="x", padx=12, pady=8)

        tk.Label(header, text="24-Channel RTSP Switchboard", font=("Segoe UI", 16, "bold")).pack(
            side="left"
        )
        tk.Button(header, text="Setup Backend Stations", command=self._setup_stations).pack(
            side="right", padx=4
        )
        tk.Button(header, text="Stop All", command=self._stop_all).pack(side="right", padx=4)
        tk.Button(header, text="Start All", command=self._start_all).pack(side="right", padx=4)

        body = tk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=12, pady=8)

        columns = 6
        for idx, channel in enumerate(self.channels):
            row = idx // columns
            col = idx % columns
            box = tk.LabelFrame(
                body,
                text=f"CH-{channel.channel:02d}",
                padx=8,
                pady=8,
                font=("Segoe UI", 10, "bold"),
            )
            box.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            body.grid_columnconfigure(col, weight=1)

            status_var = tk.StringVar(value="STOPPED")
            url_var = tk.StringVar(value=channel.rtsp_url)

            tk.Label(box, textvariable=status_var, fg="#94a3b8").pack(anchor="w")
            tk.Label(box, textvariable=url_var, wraplength=220, justify="left").pack(anchor="w")

            actions = tk.Frame(box)
            actions.pack(fill="x", pady=(6, 0))
            tk.Button(
                actions,
                text="Start",
                command=lambda c=channel.channel: self._start_channel(c),
            ).pack(side="left", fill="x", expand=True, padx=2)
            tk.Button(
                actions,
                text="Stop",
                command=lambda c=channel.channel: self._stop_channel(c),
            ).pack(side="left", fill="x", expand=True, padx=2)
            flash_button = tk.Button(
                actions,
                text="Flash Face",
                command=lambda c=channel.channel: self._flash_channel(c),
            )
            if not self.api or not channel.station_id:
                flash_button.configure(state="disabled")
            flash_button.pack(side="left", fill="x", expand=True, padx=2)

            self.cards[channel.channel] = {"status_var": status_var}

    def _write_mediamtx_config(self) -> Path:
        text = "\n".join(
            [
                "logLevel: warn",
                f"rtspAddress: :{self.rtsp_port}",
                "paths:",
                "  all_others:",
            ]
        )
        fd, tmp_path = tempfile.mkstemp(prefix="mediamtx_", suffix=".yml")
        os.close(fd)
        path = Path(tmp_path)
        path.write_text(text, encoding="utf-8")
        return path

    def _ensure_mediamtx(self) -> None:
        if self.mediamtx_process and self.mediamtx_process.poll() is None:
            return

        self.mediamtx_config_path = self._write_mediamtx_config()
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.mediamtx_process = subprocess.Popen(
            [str(self.mediamtx_bin), str(self.mediamtx_config_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )

    def _channel_by_id(self, channel_id: int) -> ChannelRuntime:
        for channel in self.channels:
            if channel.channel == channel_id:
                return channel
        raise KeyError(channel_id)

    def _set_status(self, channel_id: int, text: str) -> None:
        self.cards[channel_id]["status_var"].set(text)

    def _start_channel(self, channel_id: int) -> None:
        channel = self._channel_by_id(channel_id)
        if channel.process and channel.process.poll() is None:
            self._set_status(channel_id, "PUBLISHING")
            return

        self._ensure_mediamtx()
        if not channel.video_path.exists():
            self._set_status(channel_id, "VIDEO MISSING")
            return

        command = [
            str(self.ffmpeg_bin),
            "-hide_banner",
            "-loglevel",
            "error",
            "-stream_loop",
            "-1",
            "-re",
            "-i",
            str(channel.video_path),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-tune",
            "zerolatency",
            "-g",
            "8",
            "-keyint_min",
            "8",
            "-sc_threshold",
            "0",
            "-pix_fmt",
            "yuv420p",
            "-f",
            "rtsp",
            "-rtsp_transport",
            "tcp",
            channel.rtsp_url,
        ]
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        channel.process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )
        time.sleep(0.15)
        if channel.process.poll() is None:
            self._set_status(channel_id, "PUBLISHING")
        else:
            channel.process = None
            self._set_status(channel_id, "START FAILED")

    def _stop_channel(self, channel_id: int) -> None:
        channel = self._channel_by_id(channel_id)
        if channel.process and channel.process.poll() is None:
            channel.process.terminate()
            try:
                channel.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                channel.process.kill()
        channel.process = None
        self._set_status(channel_id, "STOPPED")

    def _start_all(self) -> None:
        for channel in self.channels:
            self._start_channel(channel.channel)

    def _flash_channel(self, channel_id: int) -> None:
        channel = self._channel_by_id(channel_id)
        if not self.api or not channel.station_id:
            self._set_status(channel_id, "FLASH N/A")
            return
        try:
            self.api.flash_station(channel.station_id)
            self._set_status(channel_id, "FLASHED")
        except Exception:
            self._set_status(channel_id, "FLASH FAILED")

    def _stop_all(self) -> None:
        for channel in self.channels:
            self._stop_channel(channel.channel)

    def _setup_stations(self) -> None:
        if not self.api:
            messagebox.showinfo("Info", "Backend setup disabled.")
            return
        try:
            self.api.setup_stations(
                channels=len(self.channels),
                station_prefix=self.station_prefix,
                rtsp_host=self.rtsp_host,
                rtsp_port=self.rtsp_port,
            )
            messagebox.showinfo("OK", "Backend station URLs updated.")
        except Exception as exc:
            messagebox.showerror("Backend Error", str(exc))

    def _on_close(self) -> None:
        self._stop_all()
        if self.mediamtx_process and self.mediamtx_process.poll() is None:
            self.mediamtx_process.terminate()
            try:
                self.mediamtx_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.mediamtx_process.kill()
        if self.mediamtx_config_path and self.mediamtx_config_path.exists():
            self.mediamtx_config_path.unlink(missing_ok=True)
        self.root.destroy()

    def run(self) -> None:
        if self.auto_start:
            self.root.after(250, self._start_all)
        self.root.mainloop()


def main() -> None:
    args = parse_args()

    ffmpeg_bin = find_ffmpeg(args.ffmpeg_bin)
    mediamtx_bin = find_mediamtx(args.mediamtx_bin)
    video_dir = Path(args.video_dir)

    channels: list[ChannelRuntime] = []
    for channel in range(1, args.channels + 1):
        channels.append(
            ChannelRuntime(
                channel=channel,
                video_path=video_dir / f"channel_{channel:02d}.mp4",
                rtsp_url=build_rtsp_url(args.rtsp_host, args.rtsp_port, channel),
            )
        )

    missing = [item.video_path for item in channels if not item.video_path.exists()]
    if missing:
        first = missing[0]
        raise RuntimeError(
            f"Missing test video files, first missing: {first}. "
            "Run scripts/generate_test_videos.py first."
        )

    if args.check_only:
        print(f"OK: ffmpeg={ffmpeg_bin}")
        print(f"OK: mediamtx={mediamtx_bin}")
        print(f"OK: channels={len(channels)} videos ready")
        return

    api: BackendApi | None = None
    if not args.skip_backend_setup:
        api = BackendApi(args.api_base)
        api.login(args.user, args.password)
        api.setup_stations(
            channels=args.channels,
            station_prefix=args.station_prefix,
            rtsp_host=args.rtsp_host,
            rtsp_port=args.rtsp_port,
        )
        station_id_map = api.resolve_station_ids(args.station_prefix, args.channels)
        for channel in channels:
            channel.station_id = station_id_map.get(channel.channel)

    controller = RtspController(
        ffmpeg_bin=ffmpeg_bin,
        mediamtx_bin=mediamtx_bin,
        channels=channels,
        api=api,
        station_prefix=args.station_prefix,
        rtsp_host=args.rtsp_host,
        rtsp_port=args.rtsp_port,
        auto_start=args.auto_start,
    )
    controller.run()


if __name__ == "__main__":
    main()
