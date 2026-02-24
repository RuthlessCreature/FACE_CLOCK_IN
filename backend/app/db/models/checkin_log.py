from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class CheckinLog(Base):
    __tablename__ = "checkin_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    station_id = Column(Integer, ForeignKey("stations.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    similarity = Column(Float, nullable=False)
    snapshot_path = Column(String(255), nullable=True)

    user = relationship("User")
    station = relationship("Station")

    __table_args__ = (
        Index("ix_checkin_user_station_time", "user_id", "station_id", "timestamp"),
    )
