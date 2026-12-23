import pytest

from app.enums import UserRole
from app.schemas import ProjectUpdate
from app.service import project_service
from app.service.exceptions import BusinessRuleError, ConflictError, ForbiddenError
from tests.helpers import make_current_user, make_project, make_user

MANAGER = make_current_user(id=1, role=UserRole.ADMIN)
OTHER_ADMIN = make_current_user(id=9, role=UserRole.ADMIN)


@pytest.fixture
def repos(fake_repo):
    class Repos:
        projects = fake_repo(project_service, "project_repository")
        tasks = fake_repo(project_service, "task_repository")
        users = fake_repo(project_service, "user_repository")

    project = make_project(manager_id=MANAGER.id)
    Repos.projects.get_by_id.return_value = project
    Repos.projects.get_for_update.return_value = project
    Repos.tasks.exists_by_project.return_value = False
    return Repos


def test_manager_deletes_an_empty_project(db, repos):
    project_service.delete_project(db, 10, MANAGER)

    repos.projects.delete.assert_called_once()
    db.commit.assert_called_once()


def test_project_with_tasks_cannot_be_deleted(db, repos):
    repos.tasks.exists_by_project.return_value = True

    with pytest.raises(ConflictError):
        project_service.delete_project(db, 10, MANAGER)
    repos.projects.delete.assert_not_called()


def test_only_the_manager_may_delete(db, repos):
    with pytest.raises(ForbiddenError):
        project_service.delete_project(db, 10, OTHER_ADMIN)


def test_project_can_only_be_handed_to_an_admin(db, repos):
    repos.users.get_for_update.return_value = make_user(id=2)

    with pytest.raises(BusinessRuleError):
        project_service.update_project(db, 10, ProjectUpdate(manager_id=2), MANAGER)
    db.commit.assert_not_called()
