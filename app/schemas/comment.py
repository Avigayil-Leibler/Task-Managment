from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CommentBase(BaseModel):
    content: str


class CommentCreate(CommentBase):
    # task_id comes from the request path and author_id from the logged-in user
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=2000)


class CommentUpdate(CommentCreate):
    pass


class CommentResponse(CommentBase):
    id: int
    task_id: int
    author_id: int
    created_at: datetime
