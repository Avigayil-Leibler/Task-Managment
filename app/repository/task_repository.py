from datetime import date, datetime, time, timedelta
from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.enums import TaskPriority, TaskStatus
from app.models import Task


def get_by_id(db: Session, task_id: int) -> Optional[Task]:
    return db.get(Task, task_id)


def get_for_update(db: Session, task_id: int) -> Optional[Task]:
    stmt = (
        select(Task)
        .where(Task.id == task_id)
        .with_hint(Task, "WITH (UPDLOCK, ROWLOCK)", "mssql")
        .execution_options(populate_existing=True)
    )
    return db.scalars(stmt).first()


def search(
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
) -> List[Task]:
    stmt = select(Task)
    # every filter is optional: it is added only when a value was given
    if title is not None:
        escaped = (
            title.replace("/", "//")
            .replace("%", "/%")
            .replace("_", "/_")
            .replace("[", "/[")
        )
        stmt = stmt.where(Task.title.like(f"%{escaped}%", escape="/"))
    if status is not None:
        stmt = stmt.where(Task.status == status)
    if priority is not None:
        stmt = stmt.where(Task.priority == priority)
    if assignee_id is not None:
        stmt = stmt.where(Task.assignee_id == assignee_id)
    # unassigned_only is a flag (bool), not a column: when True it means assignee_id IS NULL.
    # NOTE: assignee_id and unassigned_only must not be sent together (the result would
    # always be empty). The Service is responsible for blocking this combination.
    if unassigned_only:
        stmt = stmt.where(Task.assignee_id.is_(None))
    if project_id is not None:
        stmt = stmt.where(Task.project_id == project_id)
    if due_from is not None:
        stmt = stmt.where(Task.due_date >= due_from)
    if due_to is not None:
        stmt = stmt.where(Task.due_date <= due_to)
    # completed_at is a DateTime (date and time), so the range is built from whole days:
    # from the start of completed_from, up to but not including the day after completed_to
    if completed_from is not None:
        stmt = stmt.where(Task.completed_at >= datetime.combine(completed_from, time.min))
    if completed_to is not None:
        end = datetime.combine(completed_to + timedelta(days=1), time.min)
        stmt = stmt.where(Task.completed_at < end)
    # order_by is required when using offset (SQL Server fails without it)
    stmt = stmt.order_by(Task.id).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def claim(db: Session, task_id: int, user_id: int) -> bool:
    """Atomically assigns an unassigned task. True only if THIS call got it."""
    # The one deliberate "update" in the Repository: the check "still unassigned"
    # and the write must happen in a single SQL statement, otherwise two
    # developers could take the same task at the same moment.
    stmt = (
        update(Task)
        .where(Task.id == task_id, Task.assignee_id.is_(None))
        .values(assignee_id=user_id)
    )
    result = db.execute(stmt, execution_options={"synchronize_session": False})
    return result.rowcount == 1


def has_active_by_assignee(db: Session, user_id: int) -> bool:
    # "active" = assigned to the user and not yet DONE (includes IN_REVIEW)
    stmt = (
        select(Task.id)
        .where(Task.assignee_id == user_id, Task.status != TaskStatus.DONE)
        .limit(1)
    )
    return db.scalars(stmt).first() is not None


def unassign_done_by_assignee(db: Session, user_id: int) -> None:
    # used only when a user is deleted: their completed tasks stay DONE (with the same
    # completed_at) but no longer point at the user
    stmt = (
        update(Task)
        .where(Task.assignee_id == user_id, Task.status == TaskStatus.DONE)
        .values(assignee_id=None)
    )
    db.execute(stmt, execution_options={"synchronize_session": False})


def exists_by_project(db: Session, project_id: int) -> bool:
    stmt = select(Task.id).where(Task.project_id == project_id).limit(1)
    return db.scalars(stmt).first() is not None


def add(db: Session, task: Task) -> Task:
    db.add(task)
    db.flush()        # gets the id from the database
    db.refresh(task)  # loads server-generated values such as created_at
    return task


def delete(db: Session, task: Task) -> None:
    db.delete(task)
    db.flush()
