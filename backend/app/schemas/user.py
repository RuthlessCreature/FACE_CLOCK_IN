from pydantic import BaseModel


class UserBase(BaseModel):
    name: str
    employee_id: str
    role: str = "USER"
    status: str = "ACTIVE"


class UserCreate(UserBase):
    password: str


class UserOut(UserBase):
    id: int
    has_face_embedding: bool = False

    class Config:
        orm_mode = True
