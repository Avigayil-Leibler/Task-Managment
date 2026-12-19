"""Auth service: logging in and finding out who a token belongs to.

It knows nothing about HTTP: login returns the token as a plain string and
get_current_user receives one.
"""
from sqlalchemy.orm import Session

from app.config import settings
from app.repository import user_repository
from app.schemas import UserResponse

from .exceptions import AuthenticationError
from .mappers import user_mapper
from .security import create_access_token, decode_access_token, verify_password


def login(db: Session, username: str, password: str) -> str:
    user = user_repository.get_by_username(db, username)
    # one message for an unknown username and for a wrong password
    if user is None or not verify_password(password, user.password_hash):
        raise AuthenticationError("Invalid username or password")
    return create_access_token(
        user.id, settings.secret_key, settings.access_token_expire_minutes
    )


def get_current_user(db: Session, token: str) -> UserResponse:
    user_id = decode_access_token(token, settings.secret_key)
    # The user is loaded from the database on every request, so a deleted user is
    # rejected at once and a changed role takes effect at once.
    user = user_repository.get_by_id(db, user_id)
    if user is None:
        raise AuthenticationError("Invalid or expired token")
    return user_mapper.to_response(user)
