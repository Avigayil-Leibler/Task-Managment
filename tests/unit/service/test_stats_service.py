from app.enums import TaskStatus
from app.service import stats_service


def test_stats_are_collected_from_the_repository(db, fake_repo):
    stats = fake_repo(stats_service, "task_stats_repository")
    stats.count_total.return_value = 3
    stats.count_by_status.return_value = {status: 0 for status in TaskStatus}
    stats.count_by_developer.return_value = [(2, "Noam", 3)]
    stats.average_completion_days.return_value = None

    result = stats_service.get_stats(db)

    assert result.total_tasks == 3
    assert result.tasks_by_developer[0].task_count == 3
    assert result.average_completion_days is None