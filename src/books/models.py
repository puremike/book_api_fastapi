from datetime import date, datetime
import uuid
from sqlmodel import SQLModel, Field, Column  # type: ignore
import sqlalchemy.dialects.postgresql as pg


class Book(SQLModel, table=True):
    id: uuid.UUID = Field(
        sa_column=Column(pg.UUID, primary_key=True, nullable=False, default=uuid.uuid4)
    )
    title: str
    author: str
    publisher: str
    published_date: date
    page_count: int
    language: str
    created_at: datetime = Field(
        sa_column=Column(pg.TIMESTAMP, nullable=False, default=datetime.utcnow)  # type: ignore
    )
    updated_at: datetime = Field(
        sa_column=Column(
            pg.TIMESTAMP,
            nullable=False,
            default=datetime.utcnow,  # type: ignore
            onupdate=datetime.utcnow,  # type: ignore
        )
    )


def __repr__(self: str):
    return f"<Book {self.title}>"
