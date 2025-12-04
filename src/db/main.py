from typing import AsyncGenerator
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from src.config import Config
from src.books.models import Book


engine: AsyncEngine = create_async_engine(Config.DATABASE_URL, echo=True, future=True)


async def init_db() -> None:
    async with engine.begin() as conn:
        # statement = text("SELECT 1;")
        # result = await conn.execute(statement)
        # print(result.all())

        await conn.run_sync(SQLModel.metadata.create_all)


async_session_factory = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session
