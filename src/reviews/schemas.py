from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ReviewReadModel(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    book_id: uuid.UUID
    rating: int
    comment: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReviewCreateModel(BaseModel):
    rating: int = Field(le=5)
    comment: str
