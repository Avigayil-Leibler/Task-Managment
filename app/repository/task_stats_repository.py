from typing import Dict, List, Optional, Tuple

from sqlalchemy import Float, cast, func, literal_column, select
from sqlalchemy.orm import Session

from app.enums import TaskStatus, UserRole
from app.models import Task, User


def count_total(db: Session) -> int:
    stmt = select(func.count(Task.id))
    return db.scalar(stmt) or 0


def count_by_status(db: Session) -> Dict[TaskStatus, int]:
    stmt = select(Task.status, func.count(Task.id)).group_by(Task.status)
    counts = {status: count for status, count in db.execute(stmt).all()}
    # statuses with no tasks do not appear in the query, so fill them with 0
    return {status: counts.get(status, 0) for status in TaskStatus}


def count_by_developer(db: Session) -> List[Tuple[int, str, int]]:
    # (user_id, full_name, number of assigned tasks)
    # outer join: a developer with no tasks still appears, with 0
    stmt = (
        select(User.id, User.full_name, func.count(Task.id))
        .outerjoin(Task, Task.assignee_id == User.id)
        .where(User.role == UserRole.DEVELOPER)
        .group_by(User.id, User.full_name)
        .order_by(User.id)
    )
    return [(uid, name, count) for uid, name, count in db.execute(stmt).all()]


def average_completion_days(db: Session) -> Optional[float]:
    # average of (completed_at - created_at) over completed tasks, in days.
    # NOTE: DATEDIFF(second, a, b) is SQL Server syntax.
    # If the database changes, this is the one function to rewrite.
    seconds = func.datediff(literal_column("second"), Task.created_at, Task.completed_at)
    stmt = select(func.avg(cast(seconds, Float))).where(
        Task.status == TaskStatus.DONE,
        Task.completed_at.is_not(None),
    )
    avg_seconds = db.scalar(stmt)
    if avg_seconds is None:  # no completed tasks yet
        return None
    return round(avg_seconds / 86400, 2)
