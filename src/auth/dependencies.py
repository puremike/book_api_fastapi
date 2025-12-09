from typing import Any
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from src.auth.utils import decode_access_token
from src.db.redis import is_jti_in_blocklist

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
        jti = payload["jti"]
        if not jti or await is_jti_in_blocklist(jti):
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
