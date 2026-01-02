from datetime import datetime
from typing import Any, List
import uuid
from pydantic import BaseModel, Field, EmailStr, ConfigDict, NameEmail

from src.books.schemas import BookRead
from src.reviews.schemas import ReviewReadModel


class UserCreateModel(BaseModel):
    first_name: str = Field(max_length=36)
    last_name: str = Field(max_length=36)
    username: str = Field(max_length=10)
    password: str = Field(min_length=6)
    confirm_password: str = Field(min_length=6)
    email: EmailStr = Field(max_length=40)


class UserReadModel(BaseModel):
    id: uuid.UUID
    username: str
    email: str
    first_name: str
    last_name: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# class UserReadAccountVerifyModel(UserReadModel):
#     message: str = "Account Created Successfully. Check Email Address to Verify Email"


class UserReadBooksModel(UserReadModel):
    book: list["BookRead"]
    reviews: list["ReviewReadModel"]


class UserLoginModel(BaseModel):
    password: str = Field(min_length=6)
    email: EmailStr = Field(max_length=40)


class UserLoginResponseModel(BaseModel):
    message: str
    access_token: str
    refresh_token: str
    user: dict[str, Any]


class EmailModel(BaseModel):
    addresses: List[NameEmail]


class ResetPasswordModel(BaseModel):
    password: str = Field(min_length=6)
    confirm_password: str = Field(min_length=6)


class EmailVerificationModel(BaseModel):
    email: EmailStr = Field(max_length=40)
