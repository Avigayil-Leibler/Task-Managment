from typing import List

from app.models import User
from app.schemas import UserCreate, UserResponse, UserUpdate

from ._common import apply_update


def to_model(data: UserCreate, password_hash: str) -> User:
    # המיפוי לא מצפין סיסמאות - זו לוגיקה. מקבלים hash מוכן מהשכבה שמעליו.
    return User(
        username=data.username,
        password_hash=password_hash,
        full_name=data.full_name,
        email=data.email,
        role=data.role,
    )


def apply_changes(user: User, data: UserUpdate) -> User:
    # סיסמה לא מועתקת כאן: אם נשלחה, הלוגיקה מצפינה ומעדכנת password_hash בנפרד.
    return apply_update(user, data, exclude={"password", "current_password"})


def to_response(user: User) -> UserResponse:
    # Pydantic קורא מהאובייקט רק את השדות שמוגדרים בסכמה,
    # ולכן שדות כמו password_hash לא יוצאים החוצה.
    return UserResponse.model_validate(user, from_attributes=True)


def to_response_list(users: List[User]) -> List[UserResponse]:
    return [to_response(u) for u in users]
