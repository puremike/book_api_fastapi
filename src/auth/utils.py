from datetime import datetime, timedelta, timezone
import logging
from typing import Any
import uuid
import jwt
from passlib.context import CryptContext
from src.config import Config
from itsdangerous import URLSafeSerializer

passwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def generate_hash_passwd(passwd: str) -> str:
    return passwd_context.hash(passwd)


def verify_hashed_passwd(passwd: str, hashed_passwd: str) -> bool:
    return passwd_context.verify(passwd, hashed_passwd)


def create_access_token(
    user_data: dict[Any, Any], expires_delta: timedelta, refresh: bool = False
) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "user": user_data,
        "exp": now + expires_delta,
        "iat": now,
        "jti": str(uuid.uuid4()),
        "refresh": refresh,
    }

    token: str = jwt.encode(  # type: ignore
        payload=payload,
        key=Config.JWT_SECRET,
        algorithm=Config.JWT_ALGORITHM,
    )

    return token


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        decoded_payload: dict[str, Any] = jwt.decode(  # type: ignore
            jwt=token,
            key=Config.JWT_SECRET,
            algorithms=[Config.JWT_ALGORITHM],
        )
        return decoded_payload

    except jwt.PyJWTError as e:
        logging.exception(f"Token decoding error: {e}")
        return {}


serializer = URLSafeSerializer(secret_key=Config.JWT_SECRET, salt="email-verification")


def create_safe_token(data: dict[str, Any]) -> str:
    token = serializer.dumps(data)
    return token


def decode_safe_token(token: str) -> Any:
    try:
        token_data = serializer.loads(token)
        return token_data
    except Exception as e:
        logging.error(e)
