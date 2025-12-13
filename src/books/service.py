from typing import Sequence
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import desc, select

from src.books.schemas import BookCreateModel, BookUpdateModel
from src.db.models import Book


class BookService:
    async def get_books(self, session: AsyncSession) -> Sequence[Book]:
        # USING RAW SQL BECAUSE OF ORDER BY AND GETTING ALL BOOKS ROWS
        statement = select(Book).order_by(desc(Book.created_at))
        result = await session.execute(statement)
        return result.scalars().all()

    async def get_user_books(
        self, user_id: uuid.UUID, session: AsyncSession
    ) -> Book | None:
        statement = (
            select(Book).where(Book.user_id == user_id).order_by(desc(Book.created_at))
        )
        result = await session.execute(statement)
        return result.scalars().first()

    async def get_book(self, book_id: uuid.UUID, session: AsyncSession) -> Book | None:
        statement = select(Book).where(Book.id == book_id)
        result = await session.execute(statement)
        return result.scalars().first()

    async def create_book(
        self, book_data: BookCreateModel, user_id: uuid.UUID, session: AsyncSession
    ) -> Book | None:
        book_create_dict = book_data.model_dump()
        new_book = Book(**book_create_dict)
        new_book.user_id = user_id

        session.add(new_book)
        await session.commit()
        await session.refresh(new_book)
        return new_book

    async def delete_book(
        self, book_id: uuid.UUID, session: AsyncSession
    ) -> Book | None:
        book_to_delete = await self.get_book(book_id, session)
        if book_to_delete is None:
            return None
        await session.delete(book_to_delete)
        await session.commit()
        return book_to_delete

    async def update_book(
        self, book_id: uuid.UUID, book_data: BookUpdateModel, session: AsyncSession
    ) -> Book | None:
        # fetch the book by primary key

        book_to_update = await self.get_book(book_id, session)
        if book_to_update is None:
            return None

        book_update_dict = book_data.model_dump()

        # apply updates from the pydantic model
        for k, v in book_update_dict.items():
            setattr(book_to_update, k, v)

        await session.commit()
        await session.refresh(book_to_update)
        return book_to_update
