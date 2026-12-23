"""Factories that build objects for the tests."""
from datetime import datetime
from app.enums import TaskPriority, TaskStatus, UserRole
from app.models import Project, Task, User
from app.schemas import UserResponse

NOW = datetime(2026, 1, 1, 12, 0)


def make_user(id=1, role=UserRole.DEVELOPER, **overrides):
    values = dict(
        id=id,
        username=f"user{id}",
        full_name=f"User {id}",
        email=f"user{id}@example.com",
        role=role,
        password_hash="not-a-real-hash",
        created_at=NOW,
    )
    values.update(overrides)
    return User(**values)


def make_current_user(id=1, role=UserRole.DEVELOPER):
    return UserResponse.model_validate(make_user(id, role), from_attributes=True)


def make_project(id=10, manager_id=1):
    return Project(id=id, name="Project", manager_id=manager_id, created_at=NOW)


def make_task(id=100, status=TaskStatus.TODO, assignee_id=None, **overrides):
    values = dict(
        id=id,
        project_id=10,
        title="Task",
        priority=TaskPriority.MEDIUM,
        status=status,
        assignee_id=assignee_id,
        created_at=NOW,
        completed_at=NOW if status == TaskStatus.DONE else None,
    )
    values.update(overrides)
    return Task(**values)


def fill_generated(db, entity):
    """What the database would fill in when a new row is added."""
    entity.id = 500
    entity.created_at = NOW
    return entity
