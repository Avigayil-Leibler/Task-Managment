from datetime import datetime

from pydantic import BaseModel, Field


class CommentBase(BaseModel):
    content: str = Field(min_length=1)


class CommentCreate(CommentBase):
    task_id: int
    author_id: int


class CommentUpdate(BaseModel):
    content: str = Field(min_length=1)


class CommentResponse(CommentBase):
    id: int
    task_id: int
    author_id: int
    created_at: datetime
