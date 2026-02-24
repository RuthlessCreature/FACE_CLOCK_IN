import numpy as np
from deep_sort_realtime.deepsort_tracker import DeepSort
from insightface.app import FaceAnalysis

from app.core.config import get_settings
from app.services.face.embeddings import EmbeddingStore
from app.services.face.liveness_client import get_liveness_client


class FacePipeline:
    def __init__(self, embedding_store: EmbeddingStore) -> None:
        settings = get_settings()
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
        self.app = FaceAnalysis(name="buffalo_l", providers=providers)
        self.app.prepare(ctx_id=0, det_size=(640, 640))

        self.tracker = DeepSort(max_age=30, n_init=3, max_iou_distance=0.7)
        self.embedding_store = embedding_store
        self.similarity_threshold = settings.SIMILARITY_THRESHOLD
        self.track_cooldown_seconds = settings.TRACK_COOLDOWN_SECONDS
        self.last_track_hit: dict[int, float] = {}
        self.liveness_client = get_liveness_client()

    def process_frame(self, frame: np.ndarray, now_ts: float) -> list[dict]:
        faces = self.app.get(frame)
        detections = []
        for face in faces:
            x1, y1, x2, y2 = face.bbox.astype(int)
            detections.append(([x1, y1, x2 - x1, y2 - y1], float(face.det_score), "face"))

        tracks = self.tracker.update_tracks(detections, frame=frame)
        results = []
        for track in tracks:
            if not track.is_confirmed():
                continue
            track_id = track.track_id
            last_ts = self.last_track_hit.get(track_id, 0)
            if now_ts - last_ts < self.track_cooldown_seconds:
                continue

            matched_face = self._match_face(track, faces)
            if not matched_face:
                continue

            if not self.liveness_client.check(frame, matched_face.bbox):
                continue

            user_id, similarity = self.embedding_store.match(matched_face.embedding)
            if user_id is None or similarity < self.similarity_threshold:
                continue

            self.last_track_hit[track_id] = now_ts
            results.append(
                {
                    "user_id": user_id,
                    "similarity": similarity,
                    "track_id": track_id,
                    "bbox": matched_face.bbox.tolist(),
                }
            )
        return results

    def _match_face(self, track, faces):
        if not faces:
            return None
        tx1, ty1, tx2, ty2 = track.to_ltrb()
        best_face = None
        best_iou = 0.0
        for face in faces:
            x1, y1, x2, y2 = face.bbox
            iou = self._iou([tx1, ty1, tx2, ty2], [x1, y1, x2, y2])
            if iou > best_iou:
                best_iou = iou
                best_face = face
        if best_iou < 0.2:
            return None
        return best_face

    @staticmethod
    def _iou(a, b) -> float:
        x_a = max(a[0], b[0])
        y_a = max(a[1], b[1])
        x_b = min(a[2], b[2])
        y_b = min(a[3], b[3])
        inter_w = max(0, x_b - x_a)
        inter_h = max(0, y_b - y_a)
        inter_area = inter_w * inter_h
        if inter_area <= 0:
            return 0.0
        area_a = max(0, a[2] - a[0]) * max(0, a[3] - a[1])
        area_b = max(0, b[2] - b[0]) * max(0, b[3] - b[1])
        return inter_area / float(area_a + area_b - inter_area + 1e-6)
