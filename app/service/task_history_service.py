"""Task history service: reading the history of a task.

The history is written by task_service (every field change). Only the manager of
the task's project can read it.
"""
from typing import List

from sqlalchemy.orm import Session

from app.repository import project_repository, task_history_repository, task_repository
from app.schemas import TaskHistoryResponse, UserResponse

from .exceptions import ForbiddenError, NotFoundError
from .mappers import task_history_mapper


def list_task_history(
    db: Session,
    task_id: int,
    current_user: UserResponse,
    skip: int = 0,
    limit: int = 50,
) -> List[TaskHistoryResponse]:
    task = task_repository.get_by_id(db, task_id)
    if task is None:
        raise NotFoundError("Task not found")
    project = project_repository.get_by_id(db, task.project_id)
    if project is None:  # cannot happen (foreign key), but never crash on it
        raise NotFoundError("Project not found")
    # 403 and not 404: every role can see the task, the history itself is restricted
    if project.manager_id != current_user.id:
        raise ForbiddenError(
            "Only the manager of the task's project can view its history"
        )
    entries = task_history_repository.list_by_task(db, task.id, skip=skip, limit=limit)
    return task_history_mapper.to_response_list(entries)
