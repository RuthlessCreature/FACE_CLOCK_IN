import base64
import logging
from typing import Any

import cv2
import numpy as np
import requests

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LivenessClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.enabled = settings.LIVENESS_ENABLED
        self.url = settings.LIVENESS_URL
        self.timeout = settings.LIVENESS_TIMEOUT_SECONDS
        self.fail_open = settings.LIVENESS_FAIL_OPEN
        self.score_threshold = settings.LIVENESS_SCORE_THRESHOLD

    def check(self, frame: np.ndarray, bbox: list | np.ndarray) -> bool:
        if not self.enabled:
            return True
        if not self.url:
            return True
        try:
            crop = self._crop_face(frame, bbox)
            image_b64 = self._encode_image(crop)
            payload: dict[str, Any] = {"image": image_b64}
            resp = requests.post(self.url, json=payload, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            if "live" in data:
                return bool(data.get("live"))
            if "score" in data:
                threshold = data.get("threshold", self.score_threshold)
                return float(data.get("score")) >= float(threshold)
            return False
        except Exception as exc:
            logger.warning("Liveness check failed: %s", exc)
            return True if self.fail_open else False

    @staticmethod
    def _crop_face(frame: np.ndarray, bbox: list | np.ndarray) -> np.ndarray:
        x1, y1, x2, y2 = [int(v) for v in bbox]
        h, w = frame.shape[:2]
        x1 = max(0, min(x1, w - 1))
        x2 = max(0, min(x2, w))
        y1 = max(0, min(y1, h - 1))
        y2 = max(0, min(y2, h))
        if x2 <= x1 or y2 <= y1:
            return frame
        return frame[y1:y2, x1:x2]

    @staticmethod
    def _encode_image(frame: np.ndarray) -> str:
        ok, buf = cv2.imencode(".jpg", frame)
        if not ok:
            raise ValueError("Failed to encode image")
        return base64.b64encode(buf.tobytes()).decode("utf-8")


_liveness_client: LivenessClient | None = None


def get_liveness_client() -> LivenessClient:
    global _liveness_client
    if _liveness_client is None:
        _liveness_client = LivenessClient()
    return _liveness_client
