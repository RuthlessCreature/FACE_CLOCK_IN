from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.sql import func

from app.db.base_class import Base


class StorageConfig(Base):
    __tablename__ = "storage_configs"

    id = Column(Integer, primary_key=True, index=True)
    video_storage_path = Column(String(255), nullable=False)
    video_retention_days = Column(Integer, nullable=False, default=90)
    segment_seconds = Column(Integer, nullable=False, default=3600)
    snapshot_enabled = Column(Boolean, nullable=False, default=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
