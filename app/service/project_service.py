from typing import List

from sqlalchemy.orm import Session

from app.enums import UserRole
from app.models import Project
from app.repository import project_repository, task_repository, user_repository
from app.schemas import ProjectCreate, ProjectResponse, ProjectUpdate, UserResponse

from .exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from .mappers import project_mapper


def _get_or_404(db: Session, project_id: int) -> Project:
    project = project_repository.get_by_id(db, project_id)
    if project is None:
        raise NotFoundError("Project not found")
    return project


# --------------------------------------------------------- admin only (API)

def create_project(
    db: Session, data: ProjectCreate, current_user: UserResponse
) -> ProjectResponse:
    # The creator becomes the project's manager, so manager_id never comes
    # from the client.
    project = project_mapper.to_model(data, current_user.id)
    project_repository.add(db, project)
    db.commit()
    return project_mapper.to_response(project)


def update_project(
    db: Session, project_id: int, data: ProjectUpdate, current_user: UserResponse
) -> ProjectResponse:
    project = _get_or_404(db, project_id)

    # Resource-level permission: any admin can see the project, but only the
    # admin who manages it may change it. 403 (not 404): the project is visible
    # to everyone, so there is nothing to hide.
    if project.manager_id != current_user.id:
        raise ForbiddenError("Only the project's manager can update it")

    # Handing the project over to another manager: the new manager must exist
    # and must be an admin.
    new_manager_id = data.model_dump(exclude_unset=True).get("manager_id")
    if new_manager_id is not None and new_manager_id != project.manager_id:
        new_manager = user_repository.get_for_update(db, new_manager_id)
        if new_manager is None:
            raise NotFoundError("New manager not found")
        if new_manager.role != UserRole.ADMIN:
            raise BusinessRuleError("A project can only be managed by an admin")

    project_mapper.apply_changes(project, data)
    db.commit()
    return project_mapper.to_response(project)


def delete_project(
    db: Session, project_id: int, current_user: UserResponse
) -> None:
    project = project_repository.get_for_update(db, project_id)
    if project is None:
        raise NotFoundError("Project not found")
    if project.manager_id != current_user.id:
        raise ForbiddenError("Only the project's manager can delete it")
    # The database cascades a project delete to its tasks, so the rule "a project
    # with tasks cannot be deleted" must be enforced here, before the delete.
    if task_repository.exists_by_project(db, project.id):
        raise ConflictError("Cannot delete a project that has tasks")
    project_repository.delete(db, project)
    db.commit()


# ------------------------------------------------------ every role may view

def get_project(db: Session, project_id: int) -> ProjectResponse:
    return project_mapper.to_response(_get_or_404(db, project_id))


def list_projects(
    db: Session, skip: int = 0, limit: int = 50
) -> List[ProjectResponse]:
    return project_mapper.to_response_list(
        project_repository.list_all(db, skip, limit)
    )
