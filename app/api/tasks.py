from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.enums import TaskPriority, TaskStatus, UserRole
from app.schemas import TaskCreate, TaskResponse, TaskUpdate, UserResponse
from app.service import task_service

from .deps import get_current_user, require_roles

# every route here requires a logged-in user; stricter rules are added per route
router = APIRouter(
    prefix="/tasks", tags=["tasks"], dependencies=[Depends(get_current_user)]
)


# ------------------------------------------------------------ every role (view)

@router.get("", response_model=List[TaskResponse])
def search_tasks(
    title: Optional[str] = None,
    # the query parameter is called "status"; the Python name differs to avoid
    # clashing with fastapi's own "status" module
    task_status: Optional[TaskStatus] = Query(None, alias="status"),
    priority: Optional[TaskPriority] = None,
    assignee_id: Optional[int] = None,
    unassigned_only: bool = False,
    project_id: Optional[int] = None,
    due_from: Optional[date] = None,
    due_to: Optional[date] = None,
    completed_from: Optional[date] = None,
    completed_to: Optional[date] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return task_service.search_tasks(
        db,
        title=title,
        status=task_status,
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


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    return task_service.get_task(db, task_id)


# ------------------------------------------------------------------- admin only
# The Service additionally requires the admin to be the manager of the task's project.

@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    return task_service.create_task(db, data, current_user)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    # the status cannot be changed here, only through the actions below
    return task_service.update_task(db, task_id, data, current_user)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    task_service.delete_task(db, task_id, current_user)


@router.post("/{task_id}/approve", response_model=TaskResponse)
def approve_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    # IN_REVIEW -> DONE
    return task_service.approve_task(db, task_id, current_user)


@router.post("/{task_id}/return", response_model=TaskResponse)
def return_task_for_fixing(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    # IN_REVIEW -> IN_PROGRESS
    return task_service.return_for_fixing(db, task_id, current_user)


# -------------------------------------------------------------- developer only

@router.post("/{task_id}/take", response_model=TaskResponse)
def take_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.DEVELOPER)),
):
    # an unassigned task becomes the developer's: TODO -> IN_PROGRESS
    return task_service.take_task(db, task_id, current_user)


@router.post("/{task_id}/release", response_model=TaskResponse)
def release_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.DEVELOPER)),
):
    # the responsible developer gives the task back: IN_PROGRESS -> TODO
    return task_service.release_task(db, task_id, current_user)


@router.post("/{task_id}/submit", response_model=TaskResponse)
def submit_task_for_review(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.DEVELOPER)),
):
    # the responsible developer asks for approval: IN_PROGRESS -> IN_REVIEW
    return task_service.submit_for_review(db, task_id, current_user)
