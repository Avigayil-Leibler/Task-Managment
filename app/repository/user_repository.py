from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def get_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.get(User, user_id)


def get_by_username(db: Session, username: str) -> Optional[User]:
    stmt = select(User).where(User.username == username)
    return db.scalars(stmt).first()


def get_by_email(db: Session, email: str) -> Optional[User]:
    stmt = select(User).where(User.email == email)
    return db.scalars(stmt).first()


def list_all(db: Session, skip: int = 0, limit: int = 50) -> List[User]:
    stmt = select(User).order_by(User.id).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def add(db: Session, user: User) -> User:
    db.add(user)
    db.flush()        # gets the id from the database
    db.refresh(user)  # loads server-generated values such as created_at
    return user


def delete(db: Session, user: User) -> None:
    db.delete(user)
    db.flush()
