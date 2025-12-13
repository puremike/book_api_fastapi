from typing import Any, List
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from src.config import api_version
from src.auth.dependencies import RoleChecker, access_bearer_token
from src.db.main import get_session
from src.reviews.schemas import ReviewCreateModel, ReviewReadModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.reviews.services import ReviewService

admin_role_checker = RoleChecker(["admin"])
user_role_checker = RoleChecker(["user", "admin"])

review_router = APIRouter(
    prefix=f"/api/{api_version}/reviews",
    tags=["reviews"],
)

review_service = ReviewService()


@review_router.post(
    "/book/{book_id}",
    response_model=ReviewReadModel,
    status_code=status.HTTP_201_CREATED,
)
async def add_review_to_books(
    book_id: uuid.UUID,
    review_data: ReviewCreateModel,
    token_data: dict[str, Any] = Depends(access_bearer_token),
    session: AsyncSession = Depends(get_session),
    _: bool = Depends(user_role_checker),
) -> ReviewReadModel:
    user_id = token_data["user"]["user_id"]
    user_email = token_data["user"]["email"]

    current_review = await review_service.get_review(book_id, user_id, session=session)

    if current_review is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "User has already submitted a review for this book."},
        )

    new_review = await review_service.add_review_to_book(
        review_data=review_data,
        book_id=book_id,
        user_email=user_email,
        session=session,
    )

    if new_review is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Problem adding review to book."},
        )

    return ReviewReadModel.model_validate(new_review)


@review_router.delete(
    "/{review_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_review(
    review_id: uuid.UUID,
    token_data: dict[str, Any] = Depends(access_bearer_token),
    session: AsyncSession = Depends(get_session),
    _: bool = Depends(user_role_checker),
):
    user_email = token_data["user"]["email"]
    await review_service.delete_review_to_from_book(review_id, user_email, session)


@review_router.get("/", response_model=List[ReviewReadModel])
async def get_all_reviews(
    session: AsyncSession = Depends(get_session), _: bool = Depends(admin_role_checker)
):
    books = await review_service.get_all_reviews(session)

    return books


@review_router.get("/{review_id}")
async def get_review(
    review_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    _: bool = Depends(user_role_checker),
) -> ReviewReadModel:
    book = await review_service.get_review_by_id(review_id, session)

    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": f"Review with ID {review_id} not found."},
        )
    return ReviewReadModel.model_validate(book)
