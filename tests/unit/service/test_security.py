import pytest

from app.service import security
from app.service.exceptions import AuthenticationError, BusinessRuleError

SECRET = "s" * 40


def test_password_is_hashed_and_verified():
    hashed = security.hash_password("password123")

    assert hashed != "password123"
    assert security.verify_password("password123", hashed)
    assert not security.verify_password("wrong-password", hashed)


def test_password_over_72_bytes_is_rejected():
    # 37 Hebrew letters are 74 bytes
    with pytest.raises(BusinessRuleError):
        security.hash_password("א" * 37)


def test_token_returns_the_user_id():
    token = security.create_access_token(7, SECRET, 5)

    assert security.decode_access_token(token, SECRET) == 7


@pytest.mark.parametrize(
    "token",
    [
        "garbage",
        security.create_access_token(7, "x" * 40, 5),  # wrong key
        security.create_access_token(7, SECRET, -1),  # expired
    ],
)
def test_bad_token_is_rejected(token):
    with pytest.raises(AuthenticationError):
        security.decode_access_token(token, SECRET)
