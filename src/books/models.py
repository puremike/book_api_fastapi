from datetime import date, datetime, timezone
import uuid
from sqlmodel import DateTime, SQLModel, Field, Column  # type: ignore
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
        sa_column=Column(
            DateTime(timezone=True),
            default=lambda: datetime.now(timezone.utc),
            nullable=False,
        )
    )
    updated_at: datetime = Field(
        sa_column=Column(
            DateTime(timezone=True),
            default=lambda: datetime.now(timezone.utc),
            nullable=False,
            onupdate=lambda: datetime.now(timezone.utc),
        )
    )

    def __repr__(self) -> str:
        return f"<Book {self.title}>"
