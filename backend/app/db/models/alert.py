from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    station_id = Column(Integer, ForeignKey("stations.id"), nullable=False)
    type = Column(String(50), nullable=False)
    trigger_time = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resolved = Column(Boolean, default=False, nullable=False)
    resolved_time = Column(DateTime(timezone=True), nullable=True)

    station = relationship("Station")

    __table_args__ = (
        Index("ix_alert_station_time", "station_id", "trigger_time"),
    )
