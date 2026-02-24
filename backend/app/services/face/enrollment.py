import logging

import cv2
import numpy as np
from insightface.app import FaceAnalysis

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class FaceEnrollmentService:
    def __init__(self) -> None:
        settings = get_settings()
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
        self.app = FaceAnalysis(name="buffalo_l", providers=providers)
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        self.min_det_score = getattr(settings, "ENROLL_MIN_DET_SCORE", 0.6)

    def extract_embedding(self, image_bytes: bytes) -> np.ndarray:
        img = self._decode_image(image_bytes)
        faces = self.app.get(img)
        if not faces:
            raise ValueError("No face detected")

        best_face = max(faces, key=lambda face: (face.bbox[2] - face.bbox[0]) * (face.bbox[3] - face.bbox[1]))
        if best_face.det_score < self.min_det_score:
            raise ValueError("Low detection confidence")
        return best_face.embedding

    @staticmethod
    def _decode_image(image_bytes: bytes) -> np.ndarray:
        data = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid image")
        return img


_face_enrollment_service: FaceEnrollmentService | None = None


def get_face_enrollment_service() -> FaceEnrollmentService:
    global _face_enrollment_service
    if _face_enrollment_service is None:
        _face_enrollment_service = FaceEnrollmentService()
    return _face_enrollment_service
