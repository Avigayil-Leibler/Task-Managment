from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas import LoginRequest, UserResponse
from app.service import auth_service

from .deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])

# one place for the cookie attributes, so setting and deleting always match
_COOKIE_ATTRIBUTES = {
    "httponly": True,  # JavaScript cannot read the token
    "secure": settings.cookie_secure,
    "samesite": settings.cookie_samesite,
    "path": "/",
}


@router.post("/login", response_model=UserResponse)
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)):
    token = auth_service.login(db, data.username, data.password)
    # the token goes only into the cookie, never into the response body
    response.set_cookie(
        settings.cookie_name,
        token,
        max_age=settings.access_token_expire_minutes * 60,
        **_COOKIE_ATTRIBUTES,
    )
    return auth_service.get_current_user(db, token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    # Removes the cookie from the browser. The token itself stays valid until it
    # expires, so it must never be copied anywhere.
    response.delete_cookie(settings.cookie_name, **_COOKIE_ATTRIBUTES)


@router.get("/me", response_model=UserResponse)
def me(current_user: UserResponse = Depends(get_current_user)):
    return current_user
