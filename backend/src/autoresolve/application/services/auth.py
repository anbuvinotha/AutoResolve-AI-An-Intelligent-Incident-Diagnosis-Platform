"""Authentication application service."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any, Protocol

from autoresolve.core.config import Settings
from autoresolve.core.errors import ForbiddenError, UnauthorizedError, ValidationError
from autoresolve.domain.auth import normalize_role, role_at_least
from autoresolve.infrastructure.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    require_token_type,
    verify_password,
)

logger = logging.getLogger(__name__)


class SupportsUserRepo(Protocol):
    async def get_by_email(self, email: str) -> dict[str, object] | None: ...
    async def get_by_id(self, user_id: str) -> dict[str, object] | None: ...
    async def create(self, payload: dict[str, object]) -> dict[str, object]: ...
    async def list_users(self, *, limit: int = 100) -> list[dict[str, object]]: ...


class SupportsRefreshStore(Protocol):
    def hash_token(self, token: str) -> str: ...
    async def store(self, *, user_id: str, jti: str, token: str, expires_at: datetime) -> None: ...
    async def get(self, jti: str) -> dict[str, Any] | None: ...
    async def revoke(self, jti: str) -> None: ...


class SupportsAudit(Protocol):
    async def record(self, event: dict[str, object]) -> None: ...


def public_user(user: dict[str, object]) -> dict[str, object]:
    return {
        "id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "full_name": user.get("full_name"),
        "is_active": user.get("is_active", True),
    }


class AuthService:
    def __init__(
        self,
        *,
        settings: Settings,
        users: SupportsUserRepo,
        refresh_tokens: SupportsRefreshStore,
        audit: SupportsAudit,
    ) -> None:
        self._settings = settings
        self._users = users
        self._refresh = refresh_tokens
        self._audit = audit

    async def login(
        self,
        *,
        email: str,
        password: str,
        ip_address: str | None = None,
    ) -> dict[str, object]:
        if not email.strip() or not password:
            raise ValidationError("email and password are required")
        user = await self._users.get_by_email(email)
        if user is None or not verify_password(password, str(user["password_hash"])):
            await self._audit.record(
                {
                    "actor_user_id": None,
                    "action": "auth.login_failed",
                    "resource": email.strip().lower(),
                    "ip_address": ip_address,
                    "message": "invalid credentials",
                }
            )
            raise UnauthorizedError("invalid email or password")
        if not bool(user.get("is_active", True)):
            raise ForbiddenError("account is disabled")
        tokens = await self._issue_tokens(user)
        await self._audit.record(
            {
                "actor_user_id": user["id"],
                "action": "auth.login_succeeded",
                "resource": user["email"],
                "ip_address": ip_address,
            }
        )
        logger.info("login_succeeded user_id=%s role=%s", user["id"], user["role"])
        return {"user": public_user(user), **tokens}

    async def refresh(self, refresh_token: str) -> dict[str, object]:
        payload = decode_token(
            refresh_token,
            secret=self._settings.jwt_secret_key,
            algorithm=self._settings.jwt_algorithm,
        )
        require_token_type(payload, "refresh")
        jti = str(payload.get("jti") or "")
        user_id = str(payload.get("sub") or "")
        stored = await self._refresh.get(jti)
        if stored is None:
            raise UnauthorizedError("refresh token unknown")
        if stored.get("revoked_at") is not None:
            raise UnauthorizedError("refresh token revoked")
        expires_at = stored.get("expires_at")
        if isinstance(expires_at, datetime) and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if isinstance(expires_at, datetime) and expires_at < datetime.now(tz=UTC):
            raise UnauthorizedError("refresh token expired")
        if stored.get("token_hash") != self._refresh.hash_token(refresh_token):
            raise UnauthorizedError("refresh token mismatch")
        if str(stored.get("user_id")) != user_id:
            raise UnauthorizedError("refresh token subject mismatch")

        user = await self._users.get_by_id(user_id)
        if user is None or not bool(user.get("is_active", True)):
            raise UnauthorizedError("user not found or inactive")

        await self._refresh.revoke(jti)
        tokens = await self._issue_tokens(user)
        await self._audit.record(
            {
                "actor_user_id": user_id,
                "action": "auth.refresh",
                "resource": user["email"],
            }
        )
        return {"user": public_user(user), **tokens}

    async def me(self, user_id: str) -> dict[str, object]:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("user not found")
        return public_user(user)

    async def create_user(
        self,
        *,
        actor: dict[str, object],
        email: str,
        password: str,
        role: str,
        full_name: str | None = None,
    ) -> dict[str, object]:
        if not role_at_least(str(actor["role"]), "admin"):
            raise ForbiddenError("admin role required")
        if len(password) < 10:
            raise ValidationError("password must be at least 10 characters")
        try:
            user = await self._users.create(
                {
                    "email": email,
                    "password_hash": hash_password(password),
                    "role": normalize_role(role),
                    "full_name": full_name,
                }
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        await self._audit.record(
            {
                "actor_user_id": actor["id"],
                "action": "admin.user_created",
                "resource": user["email"],
                "details": {"role": user["role"]},
            }
        )
        return public_user(user)

    async def list_users(self, *, actor: dict[str, object]) -> list[dict[str, object]]:
        if not role_at_least(str(actor["role"]), "admin"):
            raise ForbiddenError("admin role required")
        users = await self._users.list_users()
        return [public_user(u) for u in users]

    async def _issue_tokens(self, user: dict[str, object]) -> dict[str, object]:
        access = create_access_token(
            subject=str(user["id"]),
            email=str(user["email"]),
            role=str(user["role"]),
            secret=self._settings.jwt_secret_key,
            algorithm=self._settings.jwt_algorithm,
            expires_minutes=self._settings.jwt_access_token_expire_minutes,
        )
        refresh, jti, expires_at = create_refresh_token(
            subject=str(user["id"]),
            secret=self._settings.jwt_secret_key,
            algorithm=self._settings.jwt_algorithm,
            expires_days=self._settings.jwt_refresh_token_expire_days,
        )
        await self._refresh.store(
            user_id=str(user["id"]),
            jti=jti,
            token=refresh,
            expires_at=expires_at,
        )
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": self._settings.jwt_access_token_expire_minutes * 60,
        }
