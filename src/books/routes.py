import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Any, List
from sqlalchemy.ext.asyncio import AsyncSession

# from src.books.books import books
from src.auth.dependencies import RoleChecker, access_bearer_token  # type: ignore
from src.books.schemas import (
    BookRead,
    BookReviewsReadModel,
    BookUpdateModel,
    BookCreateModel,
)
from src.db.main import get_session
from src.books.service import BookService
from src.config import api_version

role_checker = RoleChecker(["user", "admin"])
book_router = APIRouter(
    prefix=f"/api/{api_version}/books",
    tags=["books"],
    dependencies=[Depends(role_checker)],
)
book_service = BookService()


@book_router.get("/", response_model=List[BookRead], status_code=status.HTTP_200_OK)
async def get_books(
    session: AsyncSession = Depends(get_session),
    token_data: dict[str, Any] = Depends(access_bearer_token),
):
    print("token_data: ", token_data)
    books = await book_service.get_books(session)
    if not books:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Books not found"},
        )
    return books


@book_router.post("/", response_model=BookRead, status_code=status.HTTP_201_CREATED)
async def create_book(
    book_data: BookCreateModel,
    session: AsyncSession = Depends(get_session),
    token_data: dict[str, Any] = Depends(access_bearer_token),
) -> BookRead:
    user_id: uuid.UUID = token_data["user"]["user_id"]
    book = await book_service.create_book(book_data, user_id, session)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "problem creating book."},
        )
    return BookRead.model_validate(book)


@book_router.get(
    "/{book_id}", response_model=BookReviewsReadModel, status_code=status.HTTP_200_OK
)
async def get_book(
    book_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    token_data: dict[str, Any] = Depends(access_bearer_token),
) -> BookReviewsReadModel:
    book = await book_service.get_book(book_id, session)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": f"Book with ID {book_id} not found"},
        )
    return BookReviewsReadModel.model_validate(book)


@book_router.get("/user/me", response_model=BookRead, status_code=status.HTTP_200_OK)
async def get_me_books(
    session: AsyncSession = Depends(get_session),
    token_data: dict[str, Any] = Depends(access_bearer_token),
) -> BookRead:
    user_id: uuid.UUID = token_data["user"]["user_id"]
    book = await book_service.get_user_books(user_id, session)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": f"Book with UserID {user_id} not found"},
        )
    return BookRead.model_validate(book)


@book_router.get(
    "/user/{user_id}",
    response_model=BookRead,
    status_code=status.HTTP_200_OK,
)
async def get_user_books(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    token_data: dict[str, Any] = Depends(access_bearer_token),
) -> BookRead:
    book = await book_service.get_user_books(user_id, session)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": f"Book with UserID {user_id} not found"},
        )
    return BookRead.model_validate(book)


@book_router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_book(
    book_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    token_data: dict[str, Any] = Depends(access_bearer_token),
) -> None:
    book_to_delete = await book_service.delete_book(book_id, session)
    if book_to_delete is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": f"Book with ID {book_id} not found"},
        )


@book_router.put(
    "/{book_id}",
    response_model=BookRead,
    status_code=status.HTTP_200_OK,
)
async def update_book(
    book_id: uuid.UUID,
    book_data: BookUpdateModel,
    session: AsyncSession = Depends(get_session),
    token_data: dict[str, Any] = Depends(access_bearer_token),
) -> BookRead:
    book_to_update = await book_service.update_book(book_id, book_data, session)
    if book_to_update is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": f"Book with ID {book_id} not found"},
        )
    return BookRead.model_validate(book_to_update)


# IN-MEMORY CRUD WITH books
# @book_router.get("/", response_model=List[Book], status_code=status.HTTP_200_OK)
# async def get_books():
#     return books


# @book_router.post("/", response_model=Book, status_code=status.HTTP_201_CREATED)
# async def create_book(book_data: Book) -> Book:
#     new_book = book_data
#     books.append(new_book)
#     return new_book


# @book_router.get("/{book_id}", response_model=Book, status_code=status.HTTP_200_OK)
# async def get_book(book_id: int) -> Book:
#     for book in books:
#         if book_id == book.id:
#             return book
#     raise HTTPException(
#         status_code=status.HTTP_404_NOT_FOUND,
#         detail={"message": f"Book with ID {book_id} not found"},
#     )


# @book_router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
# async def delete_book(book_id: int):
#     for index, book in enumerate(books):
#         if book_id == book.id:
#             books.pop(index)
#             return Response(status_code=status.HTTP_204_NO_CONTENT)
#     raise HTTPException(
#         status_code=status.HTTP_404_NOT_FOUND,
#         detail={"message": f"Book with ID {book_id} not found"},
#     )


# @book_router.put(
#     "/{book_id}",
#     response_model=Book,
#     status_code=status.HTTP_200_OK,
# )
# async def update_book(book_id: int, book_data: BookUpdateModel) -> Book:
#     for book in books:
#         if book_id == book.id:
#             book.title = book_data.title
#             book.author = book_data.author
#             book.publisher = book_data.publisher
#             book.page_count = book_data.page_count
#             return book

#     raise HTTPException(
#         status_code=status.HTTP_404_NOT_FOUND,
#         detail={"message": f"Book with ID {book_id} not found"},
#     )
