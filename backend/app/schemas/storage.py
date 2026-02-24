from pydantic import BaseModel, Field


class StorageConfigOut(BaseModel):
    video_storage_path: str
    video_retention_days: int
    segment_seconds: int
    snapshot_enabled: bool

    class Config:
        orm_mode = True


class StorageConfigUpdate(BaseModel):
    video_storage_path: str | None = None
    video_retention_days: int | None = Field(default=None, ge=1, le=3650)
    segment_seconds: int | None = Field(default=None, ge=30, le=86400)
    snapshot_enabled: bool | None = None
