import pytest

from app.enums import UserRole
from app.schemas import UserCreate, UserUpdate
from app.service import security, user_service
from app.service.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from tests.helpers import make_current_user, make_user

ADMIN = make_current_user(id=1, role=UserRole.ADMIN)
DEVELOPER = make_current_user(id=2)


@pytest.fixture
def repos(fake_repo):
    class Repos:
        users = fake_repo(user_service, "user_repository")
        projects = fake_repo(user_service, "project_repository")
        tasks = fake_repo(user_service, "task_repository")
        comments = fake_repo(user_service, "comment_repository")
        history = fake_repo(user_service, "task_history_repository")

    Repos.users.get_by_username.return_value = None
    Repos.users.get_by_email.return_value = None
    Repos.users.get_for_update.return_value = make_user(id=2)
    Repos.projects.list_by_manager.return_value = []
    Repos.tasks.has_active_by_assignee.return_value = False
    return Repos


def test_duplicate_username_is_rejected(db, repos):
    repos.users.get_by_username.return_value = make_user()
    data = UserCreate(
        username="user1", full_name="A", email="a@example.com", password="password123"
    )

    with pytest.raises(ConflictError):
        user_service.create_user(db, data)
    repos.users.add.assert_not_called()


def test_user_cannot_see_another_user(db, repos):
    with pytest.raises(NotFoundError):
        user_service.get_user(db, 3, DEVELOPER)


def test_user_cannot_promote_themselves(db, repos):
    with pytest.raises(ForbiddenError):
        user_service.update_user(db, 2, UserUpdate(role=UserRole.ADMIN), DEVELOPER)
    db.commit.assert_not_called()


def test_role_cannot_change_while_tasks_are_active(db, repos):
    repos.tasks.has_active_by_assignee.return_value = True

    with pytest.raises(ConflictError):
        user_service.update_user(db, 2, UserUpdate(role=UserRole.VIEWER), ADMIN)


def test_admin_cannot_change_another_users_password(db, repos):
    with pytest.raises(ForbiddenError):
        user_service.update_user(db, 2, UserUpdate(password="newpassword1"), ADMIN)


def test_password_change_needs_the_current_password(db, repos):
    user = make_user(id=2, password_hash=security.hash_password("password123"))
    repos.users.get_for_update.return_value = user
    data = UserUpdate(password="newpassword1", current_password="wrong-password")

    with pytest.raises(BusinessRuleError):
        user_service.update_user(db, 2, data, DEVELOPER)
    assert security.verify_password("password123", user.password_hash)


def test_admin_cannot_delete_themselves(db, repos):
    repos.users.get_for_update.return_value = make_user(id=1, role=UserRole.ADMIN)

    with pytest.raises(BusinessRuleError):
        user_service.delete_user(db, 1, ADMIN)
    repos.users.delete.assert_not_called()


def test_user_with_active_tasks_cannot_be_deleted(db, repos):
    repos.tasks.has_active_by_assignee.return_value = True

    with pytest.raises(ConflictError):
        user_service.delete_user(db, 2, ADMIN)
    repos.users.delete.assert_not_called()
