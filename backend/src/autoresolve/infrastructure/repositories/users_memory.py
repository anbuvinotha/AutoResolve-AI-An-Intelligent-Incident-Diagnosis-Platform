"""In-memory user / refresh / audit stores for local and tests."""

from __future__ import annotations

import asyncio
import hashlib
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from autoresolve.domain.auth import normalize_role
from autoresolve.infrastructure.auth.passwords import hash_password


def _now() -> datetime:
    return datetime.now(tz=UTC)


def _now_iso() -> str:
    return _now().replace(microsecond=0).isoformat().replace("+00:00", "Z")


class InMemoryUserRepository:
    def __init__(self) -> None:
        self._users: dict[str, dict[str, Any]] = {}
        self._by_email: dict[str, str] = {}
        self._lock = asyncio.Lock()

    async def get_by_email(self, email: str) -> dict[str, object] | None:
        async with self._lock:
            user_id = self._by_email.get(email.strip().lower())
            if not user_id:
                return None
            return deepcopy(self._users[user_id])

    async def get_by_id(self, user_id: str) -> dict[str, object] | None:
        async with self._lock:
            row = self._users.get(user_id)
            return deepcopy(row) if row else None

    async def create(self, payload: dict[str, object]) -> dict[str, object]:
        async with self._lock:
            email = str(payload["email"]).strip().lower()
            if email in self._by_email:
                raise ValueError("email already registered")
            user_id = str(payload.get("id") or uuid4())
            row = {
                "id": user_id,
                "email": email,
                "password_hash": str(payload["password_hash"]),
                "role": normalize_role(str(payload.get("role") or "viewer")),
                "full_name": payload.get("full_name"),
                "is_active": bool(payload.get("is_active", True)),
                "created_at": _now_iso(),
                "updated_at": _now_iso(),
            }
            self._users[user_id] = row
            self._by_email[email] = user_id
            return deepcopy(row)

    async def list_users(self, *, limit: int = 100) -> list[dict[str, object]]:
        async with self._lock:
            rows = sorted(self._users.values(), key=lambda r: str(r["email"]))
            return [deepcopy(r) for r in rows[:limit]]

    async def seed_defaults(self) -> None:
        """Seed demo users if empty (local/test)."""

        async with self._lock:
            if self._users:
                return
        defaults = [
            ("admin@autoresolve.example.com", "ChangeMeAdmin!", "admin", "Platform Admin"),
            ("engineer@autoresolve.example.com", "ChangeMeEng!", "engineer", "On-call Engineer"),
            ("viewer@autoresolve.example.com", "ChangeMeView!", "viewer", "Read-only Viewer"),
        ]
        for email, password, role, name in defaults:
            await self.create(
                {
                    "email": email,
                    "password_hash": hash_password(password),
                    "role": role,
                    "full_name": name,
                }
            )


class InMemoryRefreshTokenStore:
    def __init__(self) -> None:
        self._rows: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    async def store(
        self,
        *,
        user_id: str,
        jti: str,
        token: str,
        expires_at: datetime,
    ) -> None:
        async with self._lock:
            self._rows[jti] = {
                "user_id": user_id,
                "jti": jti,
                "token_hash": self.hash_token(token),
                "expires_at": expires_at,
                "revoked_at": None,
            }

    async def get(self, jti: str) -> dict[str, Any] | None:
        async with self._lock:
            row = self._rows.get(jti)
            return deepcopy(row) if row else None

    async def revoke(self, jti: str) -> None:
        async with self._lock:
            row = self._rows.get(jti)
            if row and row.get("revoked_at") is None:
                row["revoked_at"] = _now()

    async def revoke_all_for_user(self, user_id: str) -> None:
        async with self._lock:
            for row in self._rows.values():
                if row["user_id"] == user_id and row.get("revoked_at") is None:
                    row["revoked_at"] = _now()


class InMemoryAuditStore:
    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._lock = asyncio.Lock()

    async def record(self, event: dict[str, object]) -> None:
        async with self._lock:
            row = {
                "id": str(uuid4()),
                "actor_user_id": event.get("actor_user_id"),
                "action": event.get("action"),
                "resource": event.get("resource"),
                "details": event.get("details") or {},
                "ip_address": event.get("ip_address"),
                "message": event.get("message"),
                "created_at": _now_iso(),
            }
            self._events.append(row)
