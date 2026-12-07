from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ProjectBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None


class ProjectCreate(ProjectBase):
    manager_id: int


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    manager_id: Optional[int] = None


class ProjectResponse(ProjectBase):
    id: int
    manager_id: int
    created_at: datetime
