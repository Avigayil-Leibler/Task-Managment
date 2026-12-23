"""The status flow: take, submit, approve, return and release."""
import pytest

from app.enums import TaskStatus, UserRole
from app.service import task_service
from app.service.exceptions import BusinessRuleError, ConflictError, ForbiddenError
from tests.helpers import NOW, make_current_user, make_project, make_task, make_user

DEVELOPER = make_current_user(id=2)
MANAGER = make_current_user(id=1, role=UserRole.ADMIN)


@pytest.fixture
def repos(fake_repo, db):
    class Repos:
        tasks = fake_repo(task_service, "task_repository")
        projects = fake_repo(task_service, "project_repository")
        users = fake_repo(task_service, "user_repository")
        history = fake_repo(task_service, "task_history_repository")

    Repos.projects.get_by_id.return_value = make_project(manager_id=MANAGER.id)
    Repos.users.get_for_update.return_value = make_user(id=DEVELOPER.id)
    # the database clock that sets completed_at
    db.refresh.side_effect = lambda task, fields=None: (
        setattr(task, "completed_at", NOW) if fields else None
    )
    return Repos


def test_take_assigns_the_task_and_starts_it(db, repos):
    task = make_task()
    repos.tasks.get_for_update.return_value = task

    def claim(db_, task_id, user_id):
        task.assignee_id = user_id
        return True

    repos.tasks.claim.side_effect = claim

    result = task_service.take_task(db, task.id, DEVELOPER)

    assert result.status == TaskStatus.IN_PROGRESS
    assert result.assignee_id == DEVELOPER.id
    assert repos.history.add.call_count == 2  # assignee and status
    db.commit.assert_called_once()


def test_take_fails_when_the_task_is_already_taken(db, repos):
    repos.tasks.get_for_update.return_value = make_task(
        status=TaskStatus.IN_PROGRESS, assignee_id=9
    )

    with pytest.raises(ConflictError):
        task_service.take_task(db, 100, DEVELOPER)
    db.commit.assert_not_called()


def test_take_fails_when_the_user_is_no_longer_a_developer(db, repos):
    repos.tasks.get_for_update.return_value = make_task()
    repos.users.get_for_update.return_value = make_user(
        id=DEVELOPER.id, role=UserRole.VIEWER
    )

    with pytest.raises(BusinessRuleError):
        task_service.take_task(db, 100, DEVELOPER)
    repos.tasks.claim.assert_not_called()


@pytest.mark.parametrize(
    "action, actor, before, after",
    [
        (task_service.submit_for_review, DEVELOPER, TaskStatus.IN_PROGRESS, TaskStatus.IN_REVIEW),
        (task_service.approve_task, MANAGER, TaskStatus.IN_REVIEW, TaskStatus.DONE),
        (task_service.return_for_fixing, MANAGER, TaskStatus.IN_REVIEW, TaskStatus.RETURNED),
        (task_service.release_task, DEVELOPER, TaskStatus.IN_PROGRESS, TaskStatus.TODO),
        (task_service.submit_for_review, DEVELOPER, TaskStatus.RETURNED, TaskStatus.IN_REVIEW),
        (task_service.release_task, DEVELOPER, TaskStatus.RETURNED, TaskStatus.TODO),
    ],
)
def test_allowed_transition(db, repos, action, actor, before, after):
    repos.tasks.get_for_update.return_value = make_task(
        status=before, assignee_id=DEVELOPER.id
    )

    result = action(db, 100, actor)

    assert result.status == after
    assert (result.completed_at is not None) == (after == TaskStatus.DONE)
    db.commit.assert_called_once()


@pytest.mark.parametrize(
    "action, actor, wrong_status",
    [
        (task_service.submit_for_review, DEVELOPER, TaskStatus.IN_REVIEW),
        (task_service.approve_task, MANAGER, TaskStatus.IN_PROGRESS),
        (task_service.return_for_fixing, MANAGER, TaskStatus.DONE),
        (task_service.release_task, DEVELOPER, TaskStatus.IN_REVIEW),
    ],
)
def test_forbidden_transition(db, repos, action, actor, wrong_status):
    repos.tasks.get_for_update.return_value = make_task(
        status=wrong_status, assignee_id=DEVELOPER.id
    )

    with pytest.raises(BusinessRuleError):
        action(db, 100, actor)
    db.commit.assert_not_called()


@pytest.mark.parametrize(
    "action, actor",
    [
        (task_service.submit_for_review, make_current_user(id=9)),
        (task_service.release_task, make_current_user(id=9)),
        (task_service.approve_task, make_current_user(id=9, role=UserRole.ADMIN)),
        (task_service.return_for_fixing, make_current_user(id=9, role=UserRole.ADMIN)),
    ],
)
def test_only_the_right_person_may_act(db, repos, action, actor):
    repos.tasks.get_for_update.return_value = make_task(
        status=TaskStatus.IN_REVIEW, assignee_id=DEVELOPER.id
    )

    with pytest.raises(ForbiddenError):
        action(db, 100, actor)
