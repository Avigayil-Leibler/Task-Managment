from typing import List

from app.models import Task
from app.schemas import TaskCreate, TaskResponse, TaskUpdate

from ._common import apply_update


def to_model(data: TaskCreate) -> Task:
    return Task(
        project_id=data.project_id,
        title=data.title,
        description=data.description,
        priority=data.priority,
        status=data.status,
        due_date=data.due_date,
        assignee_id=data.assignee_id,
    )


def apply_changes(task: Task, data: TaskUpdate) -> Task:
    return apply_update(task, data)


def to_response(task: Task) -> TaskResponse:
    # Pydantic קורא מהאובייקט רק את השדות שמוגדרים בסכמה.
    return TaskResponse.model_validate(task, from_attributes=True)


def to_response_list(tasks: List[Task]) -> List[TaskResponse]:
    return [to_response(t) for t in tasks]
