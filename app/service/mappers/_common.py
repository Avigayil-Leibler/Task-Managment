from typing import Iterable

from pydantic import BaseModel


def apply_update(
    model: object,
    data: BaseModel,
    exclude: Iterable[str] = (),
) -> object:
    """מעתיק למודל רק את השדות שהלקוח שלח בפועל (exclude_unset).

    שדה שלא נשלח - לא נוגעים בו.
    שדה שנשלח עם null - נכתב כ-None (למשל ביטול שיוך משתמש למשימה).
    """
    changes = data.model_dump(exclude_unset=True, exclude=set(exclude))
    for field, value in changes.items():
        setattr(model, field, value)
    return model
