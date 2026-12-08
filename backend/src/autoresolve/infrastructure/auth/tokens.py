"""JWT access/refresh token helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from jose import JWTError, jwt  # type: ignore[import-untyped]

from autoresolve.core.errors import UnauthorizedError


def create_access_token(
    *,
    subject: str,
    email: str,
    role: str,
    secret: str,
    algorithm: str,
    expires_minutes: int,
) -> str:
    now = datetime.now(tz=UTC)
    payload = {
        "sub": subject,
        "email": email,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
        "jti": str(uuid4()),
    }
    return str(jwt.encode(payload, secret, algorithm=algorithm))


def create_refresh_token(
    *,
    subject: str,
    secret: str,
    algorithm: str,
    expires_days: int,
) -> tuple[str, str, datetime]:
    """Return (token, jti, expires_at)."""

    now = datetime.now(tz=UTC)
    expires_at = now + timedelta(days=expires_days)
    jti = str(uuid4())
    payload = {
        "sub": subject,
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": jti,
    }
    token = jwt.encode(payload, secret, algorithm=algorithm)
    return str(token), jti, expires_at


def decode_token(token: str, *, secret: str, algorithm: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, secret, algorithms=[algorithm])
    except JWTError as exc:
        raise UnauthorizedError("invalid or expired token") from exc
    if not isinstance(payload, dict):
        raise UnauthorizedError("invalid token payload")
    return payload


def require_token_type(payload: dict[str, Any], expected: str) -> None:
    if payload.get("type") != expected:
        raise UnauthorizedError(f"expected {expected} token")
