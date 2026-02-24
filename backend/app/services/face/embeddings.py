import logging

import numpy as np
from sqlalchemy.orm import Session

from app.db.models.user import User


def serialize_embedding(embedding: np.ndarray) -> bytes:
    return embedding.astype("float32").tobytes()


def deserialize_embedding(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype="float32")


class EmbeddingStore:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._embeddings: dict[int, np.ndarray] = {}
        self.reload()

    def reload(self) -> None:
        self._embeddings = {}
        users = self.db.query(User).filter(User.face_embedding.isnot(None)).all()
        for user in users:
            try:
                self._embeddings[user.id] = deserialize_embedding(user.face_embedding)
            except Exception:
                logging.getLogger(__name__).warning(
                    "Invalid embedding for user %s", user.id
                )

    def match(self, embedding: np.ndarray) -> tuple[int | None, float]:
        if not self._embeddings:
            return None, 0.0

        emb_norm = embedding / (np.linalg.norm(embedding) + 1e-6)
        best_id = None
        best_sim = -1.0
        for user_id, stored in self._embeddings.items():
            stored_norm = stored / (np.linalg.norm(stored) + 1e-6)
            similarity = float(np.dot(emb_norm, stored_norm))
            if similarity > best_sim:
                best_sim = similarity
                best_id = user_id
        return best_id, best_sim
