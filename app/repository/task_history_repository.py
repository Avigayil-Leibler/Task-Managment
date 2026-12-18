from typing import List

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import TaskHistory


def list_by_task(
    db: Session, task_id: int, skip: int = 0, limit: int = 50
) -> List[TaskHistory]:
    # newest first
    stmt = (
        select(TaskHistory)
        .where(TaskHistory.task_id == task_id)
        .order_by(TaskHistory.changed_at.desc(), TaskHistory.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def add(db: Session, entry: TaskHistory) -> TaskHistory:
    db.add(entry)
    db.flush()
    db.refresh(entry)
    return entry


def delete_by_user(db: Session, user_id: int) -> None:
    # used only when a user is deleted: the rows recorded under their name go with them
    stmt = delete(TaskHistory).where(TaskHistory.changed_by_id == user_id)
    db.execute(stmt, execution_options={"synchronize_session": False})


# No other delete on purpose: history rows are removed by the cascade when their task is deleted.
