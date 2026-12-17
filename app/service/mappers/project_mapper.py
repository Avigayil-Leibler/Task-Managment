from typing import List

from app.models import Project
from app.schemas import ProjectCreate, ProjectResponse, ProjectUpdate

from ._common import apply_update


def to_model(data: ProjectCreate, manager_id: int) -> Project:
    return Project(
        name=data.name,
        description=data.description,
        manager_id=manager_id,
    )


def apply_changes(project: Project, data: ProjectUpdate) -> Project:
    return apply_update(project, data)


def to_response(project: Project) -> ProjectResponse:
    # Pydantic קורא מהאובייקט רק את השדות שמוגדרים בסכמה.
    return ProjectResponse.model_validate(project, from_attributes=True)


def to_response_list(projects: List[Project]) -> List[ProjectResponse]:
    return [to_response(p) for p in projects]
