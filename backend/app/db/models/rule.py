from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class RuleConfig(Base):
    __tablename__ = "rule_configs"

    id = Column(Integer, primary_key=True, index=True)
    checkin_interval_minutes = Column(Integer, nullable=False, default=120)
    lock_timeout_seconds = Column(Integer, nullable=False, default=240)
    similarity_threshold = Column(Float, nullable=False, default=0.4)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    updater = relationship("User")
