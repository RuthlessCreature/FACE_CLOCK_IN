from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class CheckinOut(BaseModel):
    id: int
    user_id: int
    station_id: int
    timestamp: datetime
    similarity: float
    snapshot_path: Optional[str] = None

    class Config:
        orm_mode = True
