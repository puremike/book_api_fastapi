from sqlmodel import SQLModel, Field, Column  # type: ignore
import sqlalchemy.dialects.postgresql as pg
import uuid
from datetime import datetime, timezone


class User(SQLModel, table=True):
    id: uuid.UUID = Field(
        sa_column=Column(pg.UUID, primary_key=True, nullable=False, default=uuid.uuid4)
    )
    username: str
    email: str
    first_name: str
    last_name: str
    is_verified: bool = False
    created_at: datetime = Field(
        sa_column=Column(
            pg.TIMESTAMP, nullable=False, default=lambda: datetime.now(timezone.utc)
        )
    )
    updated_at: datetime = Field(
        sa_column=Column(
            pg.TIMESTAMP,
            nullable=False,
            default=lambda: datetime.now(timezone.utc),
            onupdate=lambda: datetime.now(timezone.utc),
        )
    )

    def __repr__(self) -> str:
        return f"<User {self.username}>"
