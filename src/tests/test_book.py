from typing import Any
from unittest.mock import Mock
from fastapi.testclient import TestClient
from src.books.schemas import BookCreateModel
from src.db.models import Book

books_prefix = "/api/v1/books"


def test_get_all_books(
    test_client: TestClient, fake_book_service: Mock, fake_mock_session: Mock
):
    response = test_client.get(url=f"{books_prefix}")

    assert fake_book_service.get_all_books_called_once()
    assert fake_book_service.get_all_books_called_once_with(fake_mock_session)


def test_create_book(
    test_client: TestClient, fake_book_service: Mock, fake_mock_session: Mock
):
    book_data: dict[str, Any] = {
        "title": "Test Title",
        "author": "Test Author",
        "publisher": "Test Publications",
        "published_date": "2024-12-10",
        "language": "English",
        "page_count": 215,
    }
    response = test_client.post(url=f"{books_prefix}", json=book_data)

    book_create_data = BookCreateModel(**book_data)
    assert fake_book_service.create_book_called_once()
    assert fake_book_service.create_book_called_once_with(
        book_create_data, fake_mock_session
    )


def test_get_book_by_id(
    test_client: TestClient,
    fake_book_service: Mock,
    test_book: Book,
    fake_mock_session: Mock,
):
    response = test_client.get(f"{books_prefix}/{test_book.id}")

    assert fake_book_service.get_book_called_once()
    assert fake_book_service.get_book_called_once_with(test_book.id, fake_mock_session)


def test_update_book_by_id(
    test_client: TestClient,
    fake_book_service: Mock,
    test_book: Book,
    fake_mock_session: Mock,
):
    response = test_client.put(f"{books_prefix}/{test_book.id}")

    assert fake_book_service.get_book_called_once()
    assert fake_book_service.get_book_called_once_with(test_book.id, fake_mock_session)
