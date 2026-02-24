import enum

from sqlalchemy import Column, DateTime, Enum, Integer, String
from sqlalchemy.sql import func

from app.db.base_class import Base


class StationStatus(str, enum.Enum):
    NORMAL = "NORMAL"
    LOCKED = "LOCKED"
    OFFLINE = "OFFLINE"


class Station(Base):
    __tablename__ = "stations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    camera_url = Column(String(255), nullable=False)
    status = Column(Enum(StationStatus, native_enum=False), default=StationStatus.OFFLINE)
    last_checkin_time = Column(DateTime(timezone=True), nullable=True)
    last_seen_time = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
