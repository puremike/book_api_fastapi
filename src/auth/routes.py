from datetime import datetime, timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from src.auth.dependencies import (
    RoleChecker,
    access_bearer_token,
    get_current_user,
    refresh_bearer_token,
)

# from src.celery_tasks import send_email_task
from src.db.models import User
from src.auth.schemas import (
    EmailModel,
    EmailVerificationModel,
    ResetPasswordModel,
    UserCreateModel,
    UserLoginModel,
    UserLoginResponseModel,
    UserReadBooksModel,
)
from src.auth.services import UserService
from src.auth.utils import (
    create_access_token,
    create_safe_token,
    decode_safe_token,
    verify_hashed_passwd,
)
from src.config import api_version, Config
from src.db.main import get_session
from src.db.redis import add_jti_to_blocklist
from src.mail import create_message, mail

auth_router = APIRouter(
    prefix=f"/api/{api_version}/auth",
    tags=["auth"],
)
role_checker = RoleChecker([""])
user_service = UserService()


@auth_router.post("/send_email", status_code=status.HTTP_201_CREATED)
async def send_email(emails: EmailModel):
    e_mails = emails.addresses

    html_body = """
    <h1>This is a test email from Book API</h1>
    <p>If you received this email, the email sending functionality is working correctly.</p>
    """

    message = create_message(
        recipients=e_mails,
        subject="Test Email",
        body=html_body,
    )

    await mail.send_message(message)

    return JSONResponse(content={"message": "Emails sent successfully"})


@auth_router.post(
    "/signup", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED
)
async def create_user(
    user_data: UserCreateModel,
    bg_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    user_exist = await user_service.user_exists(user_data.email, session)
    if user_exist:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "User already exists"},
        )

    current_user_by_username = await user_service.get_user_by_username(
        user_data.username, session
    )
    if current_user_by_username is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "Username already taken"},
        )

    new_user = await user_service.create_user(user_data, session)
    if new_user is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "problem creating user"},
        )

    token = create_safe_token({"email": user_data.email})

    link = f"http://{Config.DOMAIN}/api/{api_version}/auth/verify/{token}"
    subject = "Verify Email Address"
    html_message = f"""
        <h1>Verify your email</h1>
        <p>Please click this <a href="{link}">link<a/> to verify email</p>
    """

    message = create_message(
        recipients=[user_data.email],  # type: ignore
        subject=subject,
        body=html_message,
    )

    # await mail.send_message(message) - before adding as a background task

    ## Add mail.send_message to background tasks if needed
    bg_tasks.add_task(mail.send_message, message)

    # Use Celery task to send email asynchronously
    # send_email_task([user_data.email], subject, html_message)

    return {
        "message": "Account Created Successfully! Check Email Address to Verify Email",
        "user_data": new_user,
    }
    # return UserReadModel.model_validate(new_user)


@auth_router.get("/verify/{token}", status_code=status.HTTP_200_OK)
async def verify_account(token: str, session: AsyncSession = Depends(get_session)):
    email = decode_safe_token(token).get("email")

    user = await user_service.get_user_by_email(email, session)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "User not found"},
        )

    returnedUser = await user_service.update_user(user, {"is_verified": True}, session)
    if returnedUser.is_verified is not True:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "problem verifying account"},
        )

    return JSONResponse(content={"message": "Account verified successfully"})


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


@auth_router.post("/password_reset_request", status_code=status.HTTP_200_OK)
async def password_reset_request(
    email_verification: EmailVerificationModel,
    session: AsyncSession = Depends(get_session),
) -> JSONResponse:
    user = await user_service.get_user_by_email(email_verification.email, session)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "User not found"},
        )

    token = create_safe_token({"email": email_verification.email})

    link = f"http://{Config.DOMAIN}/api/{api_version}/auth/reset_password/{token}"
    html_message = f"""
        <h1>Reset Your Password</h1>
        <p>Please click this <a href="{link}">link<a/> to verify email</p>
    """

    message = create_message(
        recipients=[email_verification.email],  # type: ignore
        subject="Reset Your Password",
        body=html_message,
    )

    await mail.send_message(message)

    return JSONResponse(content={"message": "Password reset email sent successfully"})


@auth_router.post("/reset_password/{token}", status_code=status.HTTP_200_OK)
async def reset_password(
    reset_password: ResetPasswordModel,
    token: str,
    session: AsyncSession = Depends(get_session),
) -> JSONResponse:
    email = decode_safe_token(token).get("email")

    if reset_password.password != reset_password.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Passwords do not match"},
        )

    user = await user_service.get_user_by_email(email, session)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "User not found"},
        )

    new_password = reset_password.password
    await user_service.reset_password(user, new_password, session)
    return JSONResponse(content={"message": "Password reset successful"})
