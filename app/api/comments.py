from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.enums import UserRole
from app.schemas import CommentCreate, CommentResponse, UserResponse
from app.service import comment_service

from .deps import get_current_user, require_roles

# the task id comes from the path; every route requires a logged-in user
router = APIRouter(
    prefix="/tasks/{task_id}/comments",
    tags=["comments"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=List[CommentResponse])
def list_comments(
    task_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return comment_service.list_comments(db, task_id, skip=skip, limit=limit)


@router.post("", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def add_comment(
    task_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        require_roles(UserRole.ADMIN, UserRole.DEVELOPER)
    ),
):
    # the Service allows only the project's manager or the task's responsible developer;
    # the author is the logged-in user, never taken from the request body
    return comment_service.add_comment(db, task_id, data, current_user)
