import re
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hasher = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2 (NFR-03)."""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored Argon2 hash."""
    return password_hasher.verify(plain_password, password_hash)


def create_access_token(subject: int | str, role: str, 
                        expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token containing user ID and role (NFR-04)."""
    lifetime = expires_delta if expires_delta is not None else timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    now = datetime.now(UTC)
    expire = now + lifetime
    payload: dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "exp": expire,
        "iat": now,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "role", "iat", "exp"]},
    )
    if not isinstance(payload["sub"], str) or not re.fullmatch(r"[1-9][0-9]*", payload["sub"]):
        raise jwt.InvalidTokenError("Invalid access token subject")
    if not isinstance(payload["role"], str) or payload["role"] not in {"USER", "ADMIN"}:
        raise jwt.InvalidTokenError("Invalid access token role")
    if any(type(payload[key]) is not int for key in ("iat", "exp")):
        raise jwt.InvalidTokenError("Access token timestamps must be integers")
    if payload["exp"] <= payload["iat"]:
        raise jwt.InvalidTokenError("Invalid access token lifetime")
    return payload
