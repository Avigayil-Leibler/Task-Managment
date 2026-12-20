from typing import Optional

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.enums import UserRole
from app.schemas import UserResponse
from app.service import auth_service
from app.service.exceptions import AuthenticationError, ForbiddenError

# Reads the login token from the cookie. auto_error=False: a missing cookie is turned
# into our own AuthenticationError so every 401 has the same shape.
cookie_scheme = APIKeyCookie(name=settings.cookie_name, auto_error=False)


def get_current_user(
    request: Request,
    token: Optional[str] = Depends(cookie_scheme),
    db: Session = Depends(get_db),
) -> UserResponse:
    if token is None:
        raise AuthenticationError("Not authenticated")
    user = auth_service.get_current_user(db, token)
    # lets the request log (middleware) say who made the request
    request.state.user_id = user.id
    return user

def require_roles(*roles: UserRole):
    """Coarse role check for a route; the Service checks rights on the resource itself."""

    def checker(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
        if current_user.role not in roles:
            raise ForbiddenError("You do not have permission for this action")
        return current_user

    return checker
