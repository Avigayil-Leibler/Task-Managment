"""Statistics service: the numbers shown in the reports area."""
from sqlalchemy.orm import Session

from app.repository import task_stats_repository
from app.schemas import DeveloperTaskCount, StatsResponse


def get_stats(db: Session) -> StatsResponse:
    by_developer = [
        DeveloperTaskCount(user_id=user_id, full_name=full_name, task_count=count)
        for user_id, full_name, count in task_stats_repository.count_by_developer(db)
    ]
    return StatsResponse(
        total_tasks=task_stats_repository.count_total(db),
        tasks_by_status=task_stats_repository.count_by_status(db),
        tasks_by_developer=by_developer,
        average_completion_days=task_stats_repository.average_completion_days(db),
    )