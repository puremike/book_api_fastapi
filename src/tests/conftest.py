from datetime import datetime, date
from unittest.mock import Mock
import uuid

from fastapi.testclient import TestClient
import pytest
from src.auth.dependencies import (
    access_bearer_token,
    refresh_bearer_token,
    RoleChecker,
)

from src import app
from src.db.main import get_session
from src.db.models import Book


mock_session = Mock()
mock_user_service = Mock()
mock_book_service = Mock()

access_bearer_token = access_bearer_token
refresh_bearer_token = refresh_bearer_token
role_checker = RoleChecker(["admin"])


def override_get_session():
    yield mock_session


app.dependency_overrides[get_session] = override_get_session
app.dependency_overrides[role_checker] = Mock()
app.dependency_overrides[refresh_bearer_token] = Mock()


@pytest.fixture
def fake_mock_session() -> Mock:
    return mock_session


@pytest.fixture
def fake_user_service() -> Mock:
    return mock_user_service


@pytest.fixture
def fake_book_service() -> Mock:
    return mock_book_service


@pytest.fixture
def test_client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def test_book() -> Book:
    return Book(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        author="sample author",
        publisher="sample publisher",
        title="sample title",
        page_count=200,
        language="English",
        published_date=date.today(),
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
