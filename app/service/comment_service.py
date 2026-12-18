"""Comment service: add and read comments on tasks.

Comments are never edited or deleted here. Adding a comment is not a change of a
task field, so it is not written to the task history.
"""
from typing import List

from sqlalchemy.orm import Session

from app.models import Task
from app.repository import comment_repository, project_repository, task_repository
from app.schemas import CommentCreate, CommentResponse, UserResponse

from .exceptions import ForbiddenError, NotFoundError
from .mappers import comment_mapper


def _get_task_or_404(db: Session, task_id: int) -> Task:
    task = task_repository.get_by_id(db, task_id)
    if task is None:
        raise NotFoundError("Task not found")
    return task


def _ensure_can_comment(db: Session, task: Task, current_user: UserResponse) -> None:
    # 403 and not 404: every role can see every task, so there is nothing to hide.
    # The task's status does not matter: a DONE task can still be commented on.
    project = project_repository.get_by_id(db, task.project_id)
    if project is None:  # cannot happen (foreign key), but never crash on it
        raise NotFoundError("Project not found")
    is_manager = project.manager_id == current_user.id
    is_assignee = task.assignee_id == current_user.id
    if not (is_manager or is_assignee):
        raise ForbiddenError(
            "Only the manager of the task's project or the developer "
            "responsible for the task can comment"
        )


# ------------------------------------------------- manager and responsible developer

def add_comment(
    db: Session, task_id: int, data: CommentCreate, current_user: UserResponse
) -> CommentResponse:
    task = _get_task_or_404(db, task_id)
    _ensure_can_comment(db, task, current_user)
    # task and author come from the server, never from the client
    comment = comment_mapper.to_model(data, task.id, current_user.id)
    comment_repository.add(db, comment)
    db.commit()
    return comment_mapper.to_response(comment)


# ----------------------------------------------------------- every role (view)

def list_comments(
    db: Session, task_id: int, skip: int = 0, limit: int = 50
) -> List[CommentResponse]:
    task = _get_task_or_404(db, task_id)
    comments = comment_repository.list_by_task(db, task.id, skip=skip, limit=limit)
    return comment_mapper.to_response_list(comments)
