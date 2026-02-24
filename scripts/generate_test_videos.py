import argparse
from pathlib import Path

import cv2
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic test videos for RTSP simulation.")
    parser.add_argument("--count", type=int, default=24)
    parser.add_argument("--output-dir", default="testVideo")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=360)
    parser.add_argument("--fps", type=int, default=8)
    parser.add_argument("--duration-seconds", type=int, default=8)
    return parser.parse_args()


def _channel_color(index: int) -> tuple[int, int, int]:
    hue = (index * 37) % 180
    hsv = np.uint8([[[hue, 200, 220]]])
    bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0, 0]
    return int(bgr[0]), int(bgr[1]), int(bgr[2])


def _make_frame(channel: int, frame_index: int, total_frames: int, width: int, height: int) -> np.ndarray:
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    base_color = _channel_color(channel)
    gradient = np.linspace(0, 1, width, dtype=np.float32)
    for c in range(3):
        frame[:, :, c] = np.clip(base_color[c] * (0.3 + 0.7 * gradient), 0, 255).astype(np.uint8)

    progress = frame_index / max(total_frames - 1, 1)
    rect_x = int(progress * max(width - 120, 1))
    cv2.rectangle(frame, (rect_x, height - 70), (rect_x + 120, height - 20), (255, 255, 255), 2)

    label = f"CHANNEL {channel:02d}"
    timestamp = f"T+{frame_index / max(total_frames, 1) * 10:.2f}s"
    cv2.putText(frame, label, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (245, 245, 245), 2, cv2.LINE_AA)
    cv2.putText(frame, timestamp, (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (230, 230, 230), 2, cv2.LINE_AA)
    cv2.putText(frame, "FACE CLOCK TEST STREAM", (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (220, 220, 220), 2, cv2.LINE_AA)
    return frame


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    total_frames = args.fps * args.duration_seconds
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    generated = []
    for channel in range(1, args.count + 1):
        video_path = output_dir / f"channel_{channel:02d}.mp4"
        writer = cv2.VideoWriter(str(video_path), fourcc, args.fps, (args.width, args.height))
        if not writer.isOpened():
            raise RuntimeError(f"Cannot create video file: {video_path}")

        for frame_index in range(total_frames):
            frame = _make_frame(channel, frame_index, total_frames, args.width, args.height)
            writer.write(frame)
        writer.release()
        generated.append(video_path)

    print(f"Generated {len(generated)} test videos in {output_dir.resolve()}")


if __name__ == "__main__":
    main()
