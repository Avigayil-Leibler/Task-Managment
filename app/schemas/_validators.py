from typing import Any


def reject_null(value: Any) -> Any:
    # in an Update schema, a field that was not sent is fine (exclude_unset skips it),
    # but an explicit null would be written as None to a NOT NULL column
    if value is None:
        raise ValueError("This field cannot be null")
    return value