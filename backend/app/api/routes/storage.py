import os

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.db.models.user import User
from app.schemas.storage import StorageConfigOut, StorageConfigUpdate
from app.services.storage_config import get_or_create_storage_config

router = APIRouter(prefix="/storage", tags=["storage"])


@router.get("/", response_model=StorageConfigOut)
def get_storage_config(
    db: Session = Depends(get_db), _: User = Depends(require_admin)
) -> StorageConfigOut:
    return get_or_create_storage_config(db)


@router.put("/", response_model=StorageConfigOut)
def update_storage_config(
    payload: StorageConfigUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> StorageConfigOut:
    config = get_or_create_storage_config(db)

    if payload.video_storage_path is not None:
        config.video_storage_path = payload.video_storage_path
        os.makedirs(config.video_storage_path, exist_ok=True)
    if payload.video_retention_days is not None:
        config.video_retention_days = payload.video_retention_days
    if payload.segment_seconds is not None:
        config.segment_seconds = payload.segment_seconds
    if payload.snapshot_enabled is not None:
        config.snapshot_enabled = payload.snapshot_enabled

    db.commit()
    db.refresh(config)
    return config
