"""Creating, editing and deleting tasks by the project's manager."""
import pytest

from app.enums import TaskStatus, UserRole
from app.schemas import TaskCreate, TaskUpdate
from app.service import task_service
from app.service.exceptions import BusinessRuleError, ConflictError, NotFoundError
from tests.helpers import (
    fill_generated,
    make_current_user,
    make_project,
    make_task,
    make_user,
)

MANAGER = make_current_user(id=1, role=UserRole.ADMIN)


@pytest.fixture
def repos(fake_repo):
    class Repos:
        tasks = fake_repo(task_service, "task_repository")
        projects = fake_repo(task_service, "project_repository")
        users = fake_repo(task_service, "user_repository")
        history = fake_repo(task_service, "task_history_repository")

    project = make_project(manager_id=MANAGER.id)
    Repos.projects.get_by_id.return_value = project
    Repos.projects.get_for_update.return_value = project
    Repos.users.get_for_update.return_value = make_user(id=2)
    Repos.tasks.add.side_effect = fill_generated
    return Repos


@pytest.mark.parametrize(
    "assignee_id, expected", [(None, TaskStatus.TODO), (2, TaskStatus.IN_PROGRESS)]
)
def test_status_of_a_new_task_follows_the_assignee(db, repos, assignee_id, expected):
    data = TaskCreate(project_id=10, title="New", assignee_id=assignee_id)

    assert task_service.create_task(db, data, MANAGER).status == expected


def test_create_fails_for_a_missing_project(db, repos):
    repos.projects.get_for_update.return_value = None

    with pytest.raises(NotFoundError):
        task_service.create_task(db, TaskCreate(project_id=10, title="x"), MANAGER)


def test_task_cannot_be_assigned_to_a_viewer(db, repos):
    repos.users.get_for_update.return_value = make_user(id=2, role=UserRole.VIEWER)
    data = TaskCreate(project_id=10, title="x", assignee_id=2)

    with pytest.raises(BusinessRuleError):
        task_service.create_task(db, data, MANAGER)
    repos.tasks.add.assert_not_called()


def test_status_cannot_be_edited_directly(db, repos):
    repos.tasks.get_for_update.return_value = make_task()

    with pytest.raises(BusinessRuleError):
        task_service.update_task(db, 100, TaskUpdate(status=TaskStatus.DONE), MANAGER)


def test_completed_task_cannot_be_edited(db, repos):
    repos.tasks.get_for_update.return_value = make_task(status=TaskStatus.DONE)

    with pytest.raises(ConflictError):
        task_service.update_task(db, 100, TaskUpdate(title="New"), MANAGER)


def test_completed_task_cannot_be_deleted(db, repos):
    repos.tasks.get_for_update.return_value = make_task(status=TaskStatus.DONE)

    with pytest.raises(ConflictError):
        task_service.delete_task(db, 100, MANAGER)
    repos.tasks.delete.assert_not_called()
