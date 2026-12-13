from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project


def get_by_id(db: Session, project_id: int) -> Optional[Project]:
    return db.get(Project, project_id)


def list_all(db: Session, skip: int = 0, limit: int = 50) -> List[Project]:
    stmt = select(Project).order_by(Project.id).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def list_by_manager(
    db: Session, manager_id: int, skip: int = 0, limit: int = 50
) -> List[Project]:
    stmt = (
        select(Project)
        .where(Project.manager_id == manager_id)
        .order_by(Project.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def add(db: Session, project: Project) -> Project:
    db.add(project)
    db.flush()
    db.refresh(project)
    return project


def delete(db: Session, project: Project) -> None:
    db.delete(project)
    db.flush()