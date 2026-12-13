from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.enums import TaskPriority, TaskStatus

from ._validators import reject_null


class TaskBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.TODO
    due_date: Optional[date] = None


class TaskCreate(TaskBase):
    project_id: int
    assignee_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_date: Optional[date] = None
    assignee_id: Optional[int] = None

    @field_validator("title", "priority", "status")
    @classmethod
    def _not_null(cls, v):
        return reject_null(v)


class TaskResponse(TaskBase):
    id: int
    project_id: int
    assignee_id: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None