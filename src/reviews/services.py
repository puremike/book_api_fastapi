from typing import Sequence
import uuid
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import desc, select

from src.auth.services import UserService
from src.books.service import BookService
from src.db.models import Reviews
from src.reviews.schemas import ReviewCreateModel

user_service = UserService()
book_service = BookService()


class ReviewService:
    async def get_review(
        self, book_id: uuid.UUID, user_id: uuid.UUID, session: AsyncSession
    ) -> Reviews | None:
        statement = select(Reviews).where(
            (Reviews.book_id == book_id) & (Reviews.user_id == user_id)
        )
        result = await session.execute(statement)
        return result.scalars().first()

    async def add_review_to_book(
        self,
        review_data: ReviewCreateModel,
        book_id: uuid.UUID,
        user_email: str,
        session: AsyncSession,
    ) -> Reviews | None:
        user = await user_service.get_user_by_email(user_email, session)
        if user is None:
            raise HTTPException(
                status_code=404,
                detail={"message": f"User with email {user_email} not found"},
            )

        book = await book_service.get_book(book_id, session)
        if book is None:
            raise HTTPException(
                status_code=404, detail={"message": f"Book with ID {book_id} not found"}
            )

        review_create_dict = review_data.model_dump()
        new_review = Reviews(**review_create_dict, user_id=user.id, book_id=book.id)

        new_review.user = user
        new_review.book = book

        session.add(new_review)
        await session.commit()
        await session.refresh(new_review)

        return new_review

    async def get_review_by_id(
        self, review_id: uuid.UUID, session: AsyncSession
    ) -> Reviews | None:
        statement = select(Reviews).where(Reviews.id == review_id)

        result = await session.execute(statement)

        return result.scalars().first()

    async def get_all_reviews(self, session: AsyncSession) -> Sequence[Reviews]:
        statement = select(Reviews).order_by(desc(Reviews.created_at))

        result = await session.execute(statement)

        return result.scalars().all()

    async def delete_review_to_from_book(
        self, review_id: uuid.UUID, user_email: str, session: AsyncSession
    ):
        user = await user_service.get_user_by_email(user_email, session)

        review = await self.get_review_by_id(review_id, session)

        if not review or (review.user != user):
            raise HTTPException(
                detail="Cannot delete this review",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        await session.delete(review)
        await session.commit()
