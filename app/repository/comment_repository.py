from typing import List, Optional

from sqlalchemy import delete as sql_delete
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Comment


def get_by_id(db: Session, comment_id: int) -> Optional[Comment]:
    return db.get(Comment, comment_id)


def list_by_task(
    db: Session, task_id: int, skip: int = 0, limit: int = 50
) -> List[Comment]:
    stmt = (
        select(Comment)
        .where(Comment.task_id == task_id)
        .order_by(Comment.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def add(db: Session, comment: Comment) -> Comment:
    db.add(comment)
    db.flush()
    db.refresh(comment)
    return comment


def delete(db: Session, comment: Comment) -> None:
    db.delete(comment)
    db.flush()


def delete_by_author(db: Session, user_id: int) -> None:
    # used only when a user is deleted: everything they wrote goes with them
    # sql_delete: this module already has its own function called delete
    stmt = sql_delete(Comment).where(Comment.author_id == user_id)
    db.execute(stmt, execution_options={"synchronize_session": False})
