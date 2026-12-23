import pytest

from app.enums import UserRole
from app.schemas import CommentCreate
from app.service import comment_service
from app.service.exceptions import ForbiddenError
from tests.helpers import (
    fill_generated,
    make_current_user,
    make_project,
    make_task,
)


@pytest.fixture
def comments(fake_repo):
    tasks = fake_repo(comment_service, "task_repository")
    projects = fake_repo(comment_service, "project_repository")
    repo = fake_repo(comment_service, "comment_repository")
    tasks.get_by_id.return_value = make_task(assignee_id=2)
    projects.get_by_id.return_value = make_project(manager_id=1)
    repo.add.side_effect = fill_generated
    return repo


@pytest.mark.parametrize(
    "user",
    [make_current_user(id=1, role=UserRole.ADMIN), make_current_user(id=2)],
)
def test_manager_and_assignee_can_comment(db, comments, user):
    result = comment_service.add_comment(db, 100, CommentCreate(content="ok"), user)

    assert result.author_id == user.id


def test_other_developer_cannot_comment(db, comments):
    with pytest.raises(ForbiddenError):
        comment_service.add_comment(
            db, 100, CommentCreate(content="ok"), make_current_user(id=9)
        )
    comments.add.assert_not_called()
