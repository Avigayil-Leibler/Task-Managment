from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.enums import UserRole
from app.schemas import ProjectCreate, ProjectResponse, ProjectUpdate, UserResponse
from app.service import project_service

from .deps import get_current_user, require_roles

# every route here requires a logged-in user; stricter rules are added per route
router = APIRouter(
    prefix="/projects", tags=["projects"], dependencies=[Depends(get_current_user)]
)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    # the creator becomes the project's manager
    return project_service.create_project(db, data, current_user)


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return project_service.list_projects(db, skip=skip, limit=limit)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    return project_service.get_project(db, project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    # the Service allows only the project's own manager
    return project_service.update_project(db, project_id, data, current_user)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    project_service.delete_project(db, project_id, current_user)
