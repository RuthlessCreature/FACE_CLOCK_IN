import enum

from sqlalchemy import Column, DateTime, Enum, Integer, LargeBinary, String
from sqlalchemy.sql import func

from app.db.base_class import Base


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    OPERATOR = "OPERATOR"
    USER = "USER"


class UserStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    employee_id = Column(String(50), unique=True, index=True, nullable=False)
    face_embedding = Column(LargeBinary, nullable=True)
    role = Column(Enum(UserRole, native_enum=False), default=UserRole.USER, nullable=False)
    status = Column(Enum(UserStatus, native_enum=False), default=UserStatus.ACTIVE, nullable=False)
    hashed_password = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    @property
    def has_face_embedding(self) -> bool:
        return self.face_embedding is not None
