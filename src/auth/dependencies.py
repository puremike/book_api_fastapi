from typing import Any
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import User
from src.auth.services import UserService
from src.auth.utils import decode_access_token
from src.db.main import get_session
from src.db.redis import is_jti_in_blocklist

user_service = UserService()
security = HTTPBearer()


async def access_bearer_token(
    credentials: HTTPAuthorizationCredentials = Depends(security), refresh: bool = False
) -> dict[str, Any]:
    # print("credentials in dependency: ", credentials)
    token = credentials.credentials
    if not token or token.strip() == "":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Invalid or missing token"},
        )

    try:
        payload: dict[str, Any] = decode_access_token(token)
        jti = payload.get("jti")
        if jti is None or await is_jti_in_blocklist(jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "message": "Token is invalid or has been revoked",
                    "resolution": "Please log in again",
                },
            )
    except jwt.ExpiredSignatureError:
        msg = "Refresh token has expired" if refresh else "Token has expired"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": msg},
        )
    except jwt.InvalidTokenError:
        msg = "Invalid refresh token" if refresh else "Invalid token"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": msg},
        )

    # Validation part
    if refresh and not payload.get("refresh"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Expected a refresh token"},
        )
    if not refresh and payload.get("refresh"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Expected an access token"},
        )

    return payload


async def refresh_bearer_token(
    token_data: HTTPAuthorizationCredentials = Depends(security),
) -> dict[str, Any]:
    return await access_bearer_token(token_data, refresh=True)


async def get_current_user(
    token_data: dict[str, Any] = Depends(access_bearer_token),
    session: AsyncSession = Depends(get_session),
) -> User:
    user_email: str = token_data["user"]["email"]

    user = await user_service.get_user_by_email(user_email, session)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "User not found"},
        )

    return user


class RoleChecker:
    def __init__(self, allowed_roles: list[str]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)) -> Any:
        if not current_user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"message": "Account not verified"},
            )
        
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"message": "Operation not permitted for your role"},
            )
        return True
