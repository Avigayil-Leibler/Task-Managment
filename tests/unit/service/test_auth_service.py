import pytest

from app.config import settings
from app.service import auth_service, security
from app.service.exceptions import AuthenticationError
from tests.helpers import make_user


@pytest.fixture
def users(fake_repo):
    return fake_repo(auth_service, "user_repository")


def test_login_returns_a_token_for_the_user(db, users):
    users.get_by_username.return_value = make_user(
        id=3, password_hash=security.hash_password("password123")
    )

    token = auth_service.login(db, "user3", "password123")

    assert security.decode_access_token(token, settings.secret_key) == 3


@pytest.mark.parametrize("user_exists", [True, False])
def test_login_fails_with_the_same_message(db, users, user_exists):
    user = make_user(password_hash=security.hash_password("password123"))
    users.get_by_username.return_value = user if user_exists else None

    with pytest.raises(AuthenticationError, match="Invalid username or password"):
        auth_service.login(db, "user1", "wrong-password")


def test_token_of_a_deleted_user_is_rejected(db, users):
    users.get_by_id.return_value = None
    token = security.create_access_token(1, settings.secret_key, 5)

    with pytest.raises(AuthenticationError):
        auth_service.get_current_user(db, token)
