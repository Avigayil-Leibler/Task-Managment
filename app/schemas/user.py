from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.enums import UserRole

from ._validators import reject_null


class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    full_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    role: UserRole = UserRole.VIEWER


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(BaseModel):
    username: Optional[str] = Field(default=None, min_length=3, max_length=50)
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    # required together with password; checked by the Service, never stored
    current_password: Optional[str] = None

    @field_validator("username", "full_name", "email", "role", "password", "current_password")
    @classmethod
    def _not_null(cls, v):
        return reject_null(v)


class UserResponse(UserBase):
    # בכוונה אין כאן סיסמה או hash
    id: int
    created_at: datetime