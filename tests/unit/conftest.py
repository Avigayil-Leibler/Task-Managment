"""Fixtures shared by the unit tests: a fake database and fake repositories."""
from unittest.mock import MagicMock, create_autospec

import pytest
from sqlalchemy.orm import Session


@pytest.fixture
def db():
    return MagicMock(spec=Session)


@pytest.fixture
def fake_repo(monkeypatch):
    """Replaces a repository used by a service with a mock of the same shape."""

    def replace(service, name):
        mock = create_autospec(getattr(service, name))
        monkeypatch.setattr(service, name, mock)
        return mock

    return replace
