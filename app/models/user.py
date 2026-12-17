from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base
from app.enums import UserRole

if TYPE_CHECKING:
    from .project import Project
    from .task import Task
    from .comment import Comment


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    # שומרים hash בלבד (למשל bcrypt) ולא סיסמה גלויה
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.VIEWER)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    managed_projects: Mapped[List["Project"]] = relationship(
        back_populates="manager", passive_deletes="all"
    )
    assigned_tasks: Mapped[List["Task"]] = relationship(
        back_populates="assignee", passive_deletes="all"
    )
    comments: Mapped[List["Comment"]] = relationship(
        back_populates="author", passive_deletes="all"
    )