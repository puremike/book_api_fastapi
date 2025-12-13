from datetime import datetime, timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from src.auth.dependencies import (
    RoleChecker,
    access_bearer_token,
    get_current_user,
    refresh_bearer_token,
)
from src.db.models import User
from src.auth.schemas import (
    UserCreateModel,
    UserLoginModel,
    UserLoginResponseModel,
    UserReadBooksModel,
    UserReadModel,
)
from src.auth.services import UserService
from src.auth.utils import create_access_token, verify_hashed_passwd
from src.config import api_version, Config
from src.db.main import get_session
from src.db.redis import add_jti_to_blocklist

auth_router = APIRouter(
    prefix=f"/api/{api_version}/auth",
    tags=["auth"],
)
role_checker = RoleChecker([""])
user_service = UserService()


@auth_router.post(
    "/signup", response_model=UserReadModel, status_code=status.HTTP_201_CREATED
)
async def create_user(
    user_data: UserCreateModel, session: AsyncSession = Depends(get_session)
) -> UserReadModel:
    user_exist = await user_service.user_exists(user_data.email, session)
    if user_exist:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "User already exists"},
        )

    new_user = await user_service.create_user(user_data, session)
    if new_user is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "problem creating user"},
        )

    return UserReadModel.model_validate(new_user)


@auth_router.post(
    "/login", response_model=UserLoginResponseModel, status_code=status.HTTP_200_OK
)
async def login_user(
    login_user_data: UserLoginModel, session: AsyncSession = Depends(get_session)
) -> UserLoginResponseModel:
    email = login_user_data.email
    password = login_user_data.password

    user = await user_service.get_user_by_email(email, session)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "Invalid credentials"},
        )

    is_password_valid = verify_hashed_passwd(password, user.password_hash)
    if not is_password_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "Invalid credentials"},
        )

    access_token = create_access_token(
        user_data={
            "user_id": str(user.id),
            "email": user.email,
            "username": user.username,
            "role": user.role,
        },
        expires_delta=timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    refresh_token = create_access_token(
        user_data={
            "user_id": str(user.id),
            "email": user.email,
            "username": user.username,
            "role": user.role,
        },
        expires_delta=timedelta(days=Config.REFRESH_TOKEN_EXPIRE_DAYS),
        refresh=True,
    )

    return UserLoginResponseModel(
        message="Login successful",
        access_token=access_token,
        refresh_token=refresh_token,
        user={
            "user_id": str(user.id),
            "email": user.email,
            "username": user.username,
        },
    )


@auth_router.get("/refresh_token", status_code=status.HTTP_200_OK)
async def get_new_access_token(
    token_data: dict[str, Any] = Depends(refresh_bearer_token),
) -> JSONResponse:
    expire_timestamp = token_data["exp"]
    if datetime.fromtimestamp(expire_timestamp) > datetime.now():
        new_access_token = create_access_token(
            user_data=token_data["user"],
            expires_delta=timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
        return JSONResponse(content={"access_token": new_access_token})

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"message": "Refresh token has expired"},
    )


@auth_router.get("/logout", status_code=status.HTTP_200_OK)
async def revoke_token(
    token_data: dict[str, Any] = Depends(access_bearer_token),
) -> JSONResponse:
    jti: str = token_data["jti"]
    await add_jti_to_blocklist(jti)

    return JSONResponse(content={"message": "Logout successful"})


@auth_router.get(
    "/me", response_model=UserReadBooksModel, status_code=status.HTTP_200_OK
)
async def me_user(
    user: User = Depends(get_current_user),
    _: bool = Depends(RoleChecker(["user"])),
) -> UserReadBooksModel:
    return UserReadBooksModel.model_validate(user)
