from pydantic import BaseModel


class RuleOut(BaseModel):
    checkin_interval_minutes: int
    lock_timeout_seconds: int
    similarity_threshold: float

    class Config:
        orm_mode = True


class RuleUpdate(BaseModel):
    checkin_interval_minutes: int
    lock_timeout_seconds: int
    similarity_threshold: float
