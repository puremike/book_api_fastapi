from typing import Any
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from src.db.models import User
from src.auth.schemas import UserCreateModel
from src.auth.utils import generate_hash_passwd


class UserService:
    async def get_user_by_email(
        self, user_email: str, session: AsyncSession
    ) -> User | None:
        statement = select(User).where(User.email == user_email)
        result = await session.execute(statement)
        return result.scalars().first()

    async def get_user_by_username(
        self, user_username: str, session: AsyncSession
    ) -> User | None:
        statement = select(User).where(User.username == user_username)
        result = await session.execute(statement)
        return result.scalars().first()

    async def user_exists(self, email: str, session: AsyncSession) -> bool:
        user = await self.get_user_by_email(email, session)
        return True if user is not None else False  # type: ignore

    async def create_user(
        self, user_data: UserCreateModel, session: AsyncSession
    ) -> User | None:
        if user_data.password != user_data.confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"message": "Passwords do not match"},
            )

        user_create_dict = user_data.model_dump(exclude={"confirm_password"})

        new_user = User(**user_create_dict)
        new_user.password_hash = generate_hash_passwd(user_create_dict["password"])
        new_user.role = "user"

        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        return new_user

    async def update_user(
        self, user: User, user_data: dict[str, Any], session: AsyncSession
    ) -> User:
        for key, value in user_data.items():
            setattr(user, key, value)

        await session.commit()
        await session.refresh(user)
        return user

    async def reset_password(
        self, user: User, new_password: str, session: AsyncSession
    ) -> User:
        user.password_hash = generate_hash_passwd(new_password)
        await session.commit()
        await session.refresh(user)
        return user
