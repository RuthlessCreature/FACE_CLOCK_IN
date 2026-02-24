from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class AlertOut(BaseModel):
    id: int
    station_id: int
    type: str
    trigger_time: datetime
    resolved: bool
    resolved_time: Optional[datetime] = None

    class Config:
        orm_mode = True
