from typing import List

from app.models import Comment
from app.schemas import CommentCreate, CommentResponse, CommentUpdate

from ._common import apply_update


def to_model(data: CommentCreate, task_id: int, author_id: int) -> Comment:
    return Comment(
        task_id=task_id,
        author_id=author_id,
        content=data.content,
    )


def apply_changes(comment: Comment, data: CommentUpdate) -> Comment:
    return apply_update(comment, data)


def to_response(comment: Comment) -> CommentResponse:
    # Pydantic קורא מהאובייקט רק את השדות שמוגדרים בסכמה.
    return CommentResponse.model_validate(comment, from_attributes=True)


def to_response_list(comments: List[Comment]) -> List[CommentResponse]:
    return [to_response(c) for c in comments]
