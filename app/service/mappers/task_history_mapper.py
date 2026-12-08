from typing import List

from app.models import TaskHistory
from app.schemas import TaskHistoryCreate, TaskHistoryResponse


def to_model(data: TaskHistoryCreate) -> TaskHistory:
    return TaskHistory(
        task_id=data.task_id,
        changed_by_id=data.changed_by_id,
        field_name=data.field_name,
        old_value=data.old_value,
        new_value=data.new_value,
    )


def to_response(entry: TaskHistory) -> TaskHistoryResponse:
    # Pydantic קורא מהאובייקט רק את השדות שמוגדרים בסכמה.
    return TaskHistoryResponse.model_validate(entry, from_attributes=True)


def to_response_list(entries: List[TaskHistory]) -> List[TaskHistoryResponse]:
    return [to_response(e) for e in entries]
