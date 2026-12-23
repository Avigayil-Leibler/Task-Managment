"""
Status flow (a status changes ONLY through these actions):
    TODO         -> IN_PROGRESS   developer takes an open task, or an admin assigns it
    IN_PROGRESS  -> IN_REVIEW     the responsible developer submits it for approval
    IN_REVIEW    -> DONE          the project's admin approves (completed_at is set)
    IN_REVIEW    -> RETURNED      the project's admin returns it for fixing
    RETURNED     -> IN_REVIEW     the responsible developer submits it again
    IN_PROGRESS  -> TODO          the responsible developer returns it (no assignee)
    RETURNED     -> TODO          the responsible developer returns it (no assignee)

Invariant: a task with no assignee is TODO; a task with an assignee is never TODO.
The one exception: an admin may unassign a completed task, and it stays DONE.

Coarse role checks (who is an admin / a developer) are done by the API.
This layer checks the resource-level rules: "is it MY project / MY task".
"""
from datetime import date, datetime
from enum import Enum
from typing import Any, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.enums import TaskPriority, TaskStatus, UserRole
from app.models import Project, Task
from app.repository import (
    project_repository,
    task_history_repository,
    task_repository,
    user_repository,
)
from app.schemas import (
    TaskCreate,
    TaskHistoryCreate,
    TaskResponse,
    TaskUpdate,
    UserResponse,
)

from .exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from .mappers import task_history_mapper, task_mapper


# ---------------------------------------------------------------- helpers

def _get_or_404(db: Session, task_id: int) -> Task:
    task = task_repository.get_by_id(db, task_id)
    if task is None:
        raise NotFoundError("Task not found")
    return task


def _lock_or_404(db: Session, task_id: int) -> Task:
    task = task_repository.get_for_update(db, task_id)
    if task is None:
        raise NotFoundError("Task not found")
    return task


def _ensure_manages_project(project: Project, current_user: UserResponse) -> None:
    # 403 and not 404: every role can see every project and task,
    # so there is nothing to hide, the action itself is what is not allowed.
    if project.manager_id != current_user.id:
        raise ForbiddenError("Only the manager of the task's project can do this")


def _ensure_manages(db: Session, task: Task, current_user: UserResponse) -> None:
    project = project_repository.get_by_id(db, task.project_id)
    if project is None:  # cannot happen (foreign key), but never crash on it
        raise NotFoundError("Project not found")
    _ensure_manages_project(project, current_user)


def _ensure_assignee(task: Task, current_user: UserResponse) -> None:
    if task.assignee_id != current_user.id:
        raise ForbiddenError("Only the developer responsible for this task can do this")


def _validate_assignee(db: Session, user_id: int) -> None:
    user = user_repository.get_for_update(db, user_id)
    if user is None:
        raise NotFoundError("Assignee not found")
    if user.role != UserRole.DEVELOPER:
        raise BusinessRuleError("A task can only be assigned to a developer")


def _fmt(value: Any) -> Optional[str]:
    # history stores text, so every value is converted to a readable string
    if value is None:
        return None
    if isinstance(value, Enum):
        return str(value.value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def _log(
    db: Session,
    task_id: int,
    changed_by_id: int,
    field_name: str,
    old_value: Any,
    new_value: Any,
) -> None:
    entry = TaskHistoryCreate(
        task_id=task_id,
        changed_by_id=changed_by_id,
        field_name=field_name,
        old_value=_fmt(old_value),
        new_value=_fmt(new_value),
    )
    task_history_repository.add(db, task_history_mapper.to_model(entry))


def _set_field(
    db: Session, task: Task, field: str, new_value: Any, changed_by_id: int
) -> None:
    # The only place where a task field is changed: compares the old and the
    # new value, writes the history row, and only then changes the task.
    old_value = getattr(task, field)
    if old_value == new_value:
        return
    _log(db, task.id, changed_by_id, field, old_value, new_value)
    setattr(task, field, new_value)


def _set_status(
    db: Session, task: Task, new_status: TaskStatus, changed_by_id: int
) -> None:
    _set_field(db, task, "status", new_status, changed_by_id)
    # completed_at follows the status: set on DONE, cleared otherwise
    if new_status != TaskStatus.DONE:
        _set_field(db, task, "completed_at", None, changed_by_id)
        return
    if task.completed_at is not None:
        return
    # The one exception to "_set_field changes every field": the value comes from
    # the database clock (the same clock that sets created_at), so the two can be
    # compared safely. It must be read back before it can be written to the history.
    task.completed_at = func.now()
    db.flush()
    db.refresh(task, ["completed_at"])
    _log(db, task.id, changed_by_id, "completed_at", None, task.completed_at)


def _change_assignee(
    db: Session, task: Task, new_assignee_id: Optional[int], changed_by_id: int
) -> None:
    old_assignee_id = task.assignee_id
    if new_assignee_id == old_assignee_id:
        return
    if task.status == TaskStatus.DONE and new_assignee_id is not None:
        # a completed task may be unassigned, but not handed to someone else
        raise BusinessRuleError(
            "A completed task can only be unassigned, not given to someone else"
        )
    if new_assignee_id is not None:
        _validate_assignee(db, new_assignee_id)

    _set_field(db, task, "assignee_id", new_assignee_id, changed_by_id)

    if new_assignee_id is None:
        # a completed task stays DONE (and keeps completed_at); any other
        # task without an assignee goes back to TODO
        if task.status != TaskStatus.DONE:
            _set_status(db, task, TaskStatus.TODO, changed_by_id)
    elif old_assignee_id is None:
        _set_status(db, task, TaskStatus.IN_PROGRESS, changed_by_id)
    elif task.status == TaskStatus.IN_REVIEW:
        # handed to another developer while waiting for approval: work resumes
        _set_status(db, task, TaskStatus.IN_PROGRESS, changed_by_id)


# ------------------------------------------------- admin of the task's project

def create_task(
    db: Session, data: TaskCreate, current_user: UserResponse
) -> TaskResponse:
    project = project_repository.get_for_update(db, data.project_id)
    if project is None:
        raise NotFoundError("Project not found")
    _ensure_manages_project(project, current_user)
    if data.assignee_id is not None:
        _validate_assignee(db, data.assignee_id)

    task = task_mapper.to_model(data)
    # the client never chooses the status: it follows the assignee
    task.status = (
        TaskStatus.IN_PROGRESS if data.assignee_id is not None else TaskStatus.TODO
    )
    task_repository.add(db, task)  # flushes, so task.id exists for the history row
    _log(db, task.id, current_user.id, "created", None, task.title)
    db.commit()
    return task_mapper.to_response(task)


def update_task(
    db: Session, task_id: int, data: TaskUpdate, current_user: UserResponse
) -> TaskResponse:
    task = _lock_or_404(db, task_id)
    _ensure_manages(db, task, current_user)
    changes = data.model_dump(exclude_unset=True)

    if "status" in changes and changes["status"] != task.status:
        raise BusinessRuleError(
            "Status cannot be edited directly; use take, submit, approve or return"
        )

    if task.status == TaskStatus.DONE:
        # A completed task cannot be modified. The only allowed change is removing
        # the assignee (the task stays DONE, with the same completed_at).
        # Values equal to the current ones are not changes.
        effective = {k: v for k, v in changes.items() if getattr(task, k) != v}
        if any(k != "assignee_id" or v is not None for k, v in effective.items()):
            raise ConflictError("A completed task cannot be modified")

    # validations first, so a rejected request leaves nothing half-changed
    if "assignee_id" in changes:
        _change_assignee(db, task, changes["assignee_id"], current_user.id)

    # Not task_mapper.apply_changes: each field must be logged, and the status
    # and assignee must not be overwritten by a blind copy.
    for field in ("title", "description", "priority", "due_date"):
        if field in changes:
            _set_field(db, task, field, changes[field], current_user.id)

    db.commit()
    return task_mapper.to_response(task)


def approve_task(
    db: Session, task_id: int, current_user: UserResponse
) -> TaskResponse:
    task = _lock_or_404(db, task_id)
    _ensure_manages(db, task, current_user)
    if task.status != TaskStatus.IN_REVIEW:
        raise BusinessRuleError("Only a task waiting for review can be approved")
    _set_status(db, task, TaskStatus.DONE, current_user.id)
    db.commit()
    return task_mapper.to_response(task)


def return_for_fixing(
    db: Session, task_id: int, current_user: UserResponse
) -> TaskResponse:
    task = _lock_or_404(db, task_id)
    _ensure_manages(db, task, current_user)
    if task.status != TaskStatus.IN_REVIEW:
        raise BusinessRuleError("Only a task waiting for review can be returned")
    _set_status(db, task, TaskStatus.RETURNED, current_user.id)
    db.commit()
    return task_mapper.to_response(task)


def delete_task(db: Session, task_id: int, current_user: UserResponse) -> None:
    task = _lock_or_404(db, task_id)
    _ensure_manages(db, task, current_user)
    if task.status == TaskStatus.DONE:
        # an approved task is a record of finished work and must stay
        raise ConflictError("A completed task cannot be deleted")
    # The task's comments and history rows are deleted with it by the database
    # (ON DELETE CASCADE on comments.task_id and task_history.task_id).
    task_repository.delete(db, task)
    db.commit()


# ------------------------------------------------------------------ developer

def take_task(db: Session, task_id: int, current_user: UserResponse) -> TaskResponse:
    task = _lock_or_404(db, task_id)
    if task.assignee_id is not None:
        raise ConflictError("This task is already taken")
    if task.status == TaskStatus.DONE:
        # an unassigned completed task is not "open": taking it would reopen it
        raise BusinessRuleError("A completed task cannot be taken")

    # lock the developer's row and re-check the role before assigning
    _validate_assignee(db, current_user.id)

    # Atomic: only one of two simultaneous requests can win (see task_repository.claim).
    if not task_repository.claim(db, task.id, current_user.id):
        raise ConflictError("This task was just taken by someone else")

    db.refresh(task)  # claim wrote the assignee straight to the database
    _log(db, task.id, current_user.id, "assignee_id", None, current_user.id)
    _set_status(db, task, TaskStatus.IN_PROGRESS, current_user.id)
    db.commit()
    return task_mapper.to_response(task)


def release_task(
    db: Session, task_id: int, current_user: UserResponse
) -> TaskResponse:
    # the responsible developer gives the task back: no assignee, status TODO
    task = _lock_or_404(db, task_id)
    _ensure_assignee(task, current_user)
    if task.status not in (TaskStatus.IN_PROGRESS, TaskStatus.RETURNED):
        raise BusinessRuleError("Only a task in progress can be returned")
    _change_assignee(db, task, None, current_user.id)
    db.commit()
    return task_mapper.to_response(task)


def submit_for_review(
    db: Session, task_id: int, current_user: UserResponse
) -> TaskResponse:
    # "marked as completed" by the developer means: waiting for the admin's approval
    task = _lock_or_404(db, task_id)
    _ensure_assignee(task, current_user)
    if task.status not in (TaskStatus.IN_PROGRESS, TaskStatus.RETURNED):
        raise BusinessRuleError("Only a task in progress can be submitted for review")
    _set_status(db, task, TaskStatus.IN_REVIEW, current_user.id)
    db.commit()
    return task_mapper.to_response(task)


# ----------------------------------------------------------- every role (view)

def get_task(db: Session, task_id: int) -> TaskResponse:
    return task_mapper.to_response(_get_or_404(db, task_id))


def search_tasks(
    db: Session,
    title: Optional[str] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    assignee_id: Optional[int] = None,
    unassigned_only: bool = False,
    project_id: Optional[int] = None,
    due_from: Optional[date] = None,
    due_to: Optional[date] = None,
    completed_from: Optional[date] = None,
    completed_to: Optional[date] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[TaskResponse]:
    # the Repository's search returns nothing for this combination, so reject it
    if assignee_id is not None and unassigned_only:
        raise BusinessRuleError("assignee_id and unassigned_only cannot be combined")
    tasks = task_repository.search(
        db,
        title=title,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        unassigned_only=unassigned_only,
        project_id=project_id,
        due_from=due_from,
        due_to=due_to,
        completed_from=completed_from,
        completed_to=completed_to,
        skip=skip,
        limit=limit,
    )
    return task_mapper.to_response_list(tasks)
