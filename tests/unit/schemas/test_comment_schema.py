import pytest
from pydantic import ValidationError

from app.schemas import CommentCreate


def test_surrounding_spaces_are_removed():
    assert CommentCreate(content="  hello  ").content == "hello"


@pytest.mark.parametrize("content", ["", "   ", "a" * 2001])
def test_invalid_content_is_rejected(content):
    with pytest.raises(ValidationError):
        CommentCreate(content=content)


def test_maximum_length_is_accepted():
    assert len(CommentCreate(content="a" * 2000).content) == 2000
