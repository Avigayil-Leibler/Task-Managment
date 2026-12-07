from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TaskHistoryBase(BaseModel):
    field_name: str = Field(max_length=50)
    old_value: Optional[str] = None
    new_value: Optional[str] = None


class TaskHistoryCreate(TaskHistoryBase):
    # נוצר ע"י השכבה האמצעית בעת עדכון משימה, לא ע"י הלקוח
    task_id: int
    changed_by_id: int


class TaskHistoryResponse(TaskHistoryBase):
    id: int
    task_id: int
    changed_by_id: int
    changed_at: datetime
