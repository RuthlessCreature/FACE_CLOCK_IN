from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models.storage_config import StorageConfig


def get_or_create_storage_config(db: Session) -> StorageConfig:
    settings = get_settings()
    config = db.query(StorageConfig).order_by(StorageConfig.id.asc()).first()
    if config:
        return config

    config = StorageConfig(
        video_storage_path=settings.VIDEO_STORAGE_PATH,
        video_retention_days=settings.VIDEO_RETENTION_DAYS,
        segment_seconds=3600,
        snapshot_enabled=True,
    )
    db.add(config)
    db.commit()
    db.refresh(config)
    return config
