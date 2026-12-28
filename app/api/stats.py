from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.enums import UserRole
from app.schemas import StatsResponse
from app.service import stats_service

from .deps import require_roles

# the reports cover all tasks, so developers are not included
router = APIRouter(
    prefix="/stats",
    tags=["reports"],
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.DEVELOPER, UserRole.VIEWER))],
)


@router.get("", response_model=StatsResponse)
def get_stats(db: Session = Depends(get_db)):
    return stats_service.get_stats(db)