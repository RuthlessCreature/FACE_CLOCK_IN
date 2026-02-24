from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class StationBase(BaseModel):
    name: str
    camera_url: str
    status: str = "OFFLINE"


class StationCreate(StationBase):
    pass


class StationUpdate(BaseModel):
    name: Optional[str] = None
    camera_url: Optional[str] = None
    status: Optional[str] = None


class StationOut(StationBase):
    id: int
    last_checkin_time: Optional[datetime] = None
    last_seen_time: Optional[datetime] = None

    class Config:
        orm_mode = True
