import pytest

from app.enums import UserRole
from app.service import task_history_service
from app.service.exceptions import ForbiddenError
from tests.helpers import make_current_user, make_project, make_task


def test_only_the_project_manager_reads_the_history(db, fake_repo):
    tasks = fake_repo(task_history_service, "task_repository")
    projects = fake_repo(task_history_service, "project_repository")
    history = fake_repo(task_history_service, "task_history_repository")
    tasks.get_by_id.return_value = make_task()
    projects.get_by_id.return_value = make_project(manager_id=1)

    with pytest.raises(ForbiddenError):
        task_history_service.list_task_history(
            db, 100, make_current_user(id=9, role=UserRole.ADMIN)
        )
    history.list_by_task.assert_not_called()
