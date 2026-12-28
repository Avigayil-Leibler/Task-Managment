from typing import Dict, List, Optional

from pydantic import BaseModel

from app.enums import TaskStatus


class DeveloperTaskCount(BaseModel):
    user_id: int
    full_name: str
    task_count: int


class StatsResponse(BaseModel):
    total_tasks: int
    tasks_by_status: Dict[TaskStatus, int]
    tasks_by_developer: List[DeveloperTaskCount]
    # None when no task was completed yet
    average_completion_days: Optional[float]