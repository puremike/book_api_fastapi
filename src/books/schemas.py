from datetime import date, datetime
import uuid
from pydantic import BaseModel, ConfigDict

from src.reviews.schemas import ReviewReadModel

# class Book(BaseModel):
#     id: uuid.UUID
#     title: str
#     author: str
#     publisher: str
#     published_date: str
#     page_count: int
#     language: str
#     created_at: datetime
#     updated_at: datetime


class BookRead(BaseModel):
    id: uuid.UUID
    title: str
    author: str
    publisher: str
    user_id: uuid.UUID
    published_date: date
    page_count: int
    language: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BookReviewsReadModel(BookRead):
    reviews: list["ReviewReadModel"]


class BookCreateModel(BaseModel):
    title: str
    author: str
    publisher: str
    published_date: date
    page_count: int
    language: str


class BookUpdateModel(BaseModel):
    title: str
    author: str
    publisher: str
    page_count: int
