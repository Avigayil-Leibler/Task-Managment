from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .exceptions import AuthenticationError, BusinessRuleError

# bcrypt only reads the first 72 bytes, and newer versions raise an error above that
MAX_PASSWORD_BYTES = 72

TOKEN_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > MAX_PASSWORD_BYTES:
        raise BusinessRuleError("Password is too long (max 72 bytes)")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode("utf-8")
    if len(raw) > MAX_PASSWORD_BYTES:
        return False
    return bcrypt.checkpw(raw, password_hash.encode("utf-8"))


def create_access_token(user_id: int, secret_key: str, expires_minutes: int) -> str:
    """A signed string that carries only the user id and an expiry time.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # the standard "subject" claim must be a string
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, secret_key, algorithm=TOKEN_ALGORITHM)


def decode_access_token(token: str, secret_key: str) -> int:
    """Returns the user id from a valid token; one error for every kind of bad token."""
    try:
        payload = jwt.decode(
            token,
            secret_key,
            algorithms=[TOKEN_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise AuthenticationError("Invalid or expired token")
