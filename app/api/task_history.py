from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.enums import UserRole
from app.schemas import TaskHistoryResponse, UserResponse
from app.service import task_history_service

from .deps import get_current_user, require_roles

# the task id comes from the path; every route requires a logged-in user
router = APIRouter(
    prefix="/tasks/{task_id}/history",
    tags=["task history"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=List[TaskHistoryResponse])
def list_task_history(
    task_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(require_roles(UserRole.ADMIN)),
):
    # newest first; the Service allows only the manager of the task's project
    return task_history_service.list_task_history(
        db, task_id, current_user, skip=skip, limit=limit
    )
