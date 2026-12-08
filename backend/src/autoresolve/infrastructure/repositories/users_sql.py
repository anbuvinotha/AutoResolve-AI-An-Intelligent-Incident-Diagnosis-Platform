"""SQLAlchemy user / refresh / audit repositories."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from autoresolve.domain.auth import normalize_role
from autoresolve.infrastructure.auth.passwords import hash_password
from autoresolve.infrastructure.db.models_auth import (
    AuditEventRecord,
    RefreshTokenRecord,
    UserRecord,
)


class SqlAlchemyUserRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def get_by_email(self, email: str) -> dict[str, object] | None:
        async with self._session_factory() as session:
            row = await session.scalar(
                select(UserRecord).where(UserRecord.email == email.strip().lower())
            )
            return row.to_dict() if row else None

    async def get_by_id(self, user_id: str) -> dict[str, object] | None:
        async with self._session_factory() as session:
            row = await session.get(UserRecord, user_id)
            return row.to_dict() if row else None

    async def create(self, payload: dict[str, object]) -> dict[str, object]:
        async with self._session_factory() as session:
            email = str(payload["email"]).strip().lower()
            existing = await session.scalar(select(UserRecord).where(UserRecord.email == email))
            if existing is not None:
                raise ValueError("email already registered")
            row = UserRecord(
                id=str(payload.get("id") or uuid4()),
                email=email,
                password_hash=str(payload["password_hash"]),
                role=normalize_role(str(payload.get("role") or "viewer")),
                full_name=str(payload["full_name"]) if payload.get("full_name") else None,
                is_active=bool(payload.get("is_active", True)),
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
            return row.to_dict()

    async def list_users(self, *, limit: int = 100) -> list[dict[str, object]]:
        async with self._session_factory() as session:
            rows = (
                await session.scalars(
                    select(UserRecord).order_by(UserRecord.email.asc()).limit(limit)
                )
            ).all()
            return [r.to_dict() for r in rows]

    async def seed_defaults(self) -> None:
        async with self._session_factory() as session:
            count = len((await session.scalars(select(UserRecord).limit(1))).all())
            if count:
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


class SqlAlchemyRefreshTokenStore:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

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
        async with self._session_factory() as session:
            session.add(
                RefreshTokenRecord(
                    user_id=user_id,
                    jti=jti,
                    token_hash=self.hash_token(token),
                    expires_at=expires_at,
                )
            )
            await session.commit()

    async def get(self, jti: str) -> dict[str, Any] | None:
        async with self._session_factory() as session:
            row = await session.scalar(
                select(RefreshTokenRecord).where(RefreshTokenRecord.jti == jti)
            )
            if row is None:
                return None
            return {
                "user_id": row.user_id,
                "jti": row.jti,
                "token_hash": row.token_hash,
                "expires_at": row.expires_at,
                "revoked_at": row.revoked_at,
            }

    async def revoke(self, jti: str) -> None:
        async with self._session_factory() as session:
            row = await session.scalar(
                select(RefreshTokenRecord).where(RefreshTokenRecord.jti == jti)
            )
            if row is not None and row.revoked_at is None:
                row.revoked_at = datetime.now(tz=UTC)
                await session.commit()

    async def revoke_all_for_user(self, user_id: str) -> None:
        async with self._session_factory() as session:
            rows = (
                await session.scalars(
                    select(RefreshTokenRecord).where(
                        RefreshTokenRecord.user_id == user_id,
                        RefreshTokenRecord.revoked_at.is_(None),
                    )
                )
            ).all()
            now = datetime.now(tz=UTC)
            for row in rows:
                row.revoked_at = now
            await session.commit()


class SqlAlchemyAuditStore:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def record(self, event: dict[str, object]) -> None:
        async with self._session_factory() as session:
            session.add(
                AuditEventRecord(
                    actor_user_id=str(event["actor_user_id"])
                    if event.get("actor_user_id")
                    else None,
                    action=str(event.get("action") or "unknown"),
                    resource=str(event["resource"]) if event.get("resource") else None,
                    details=event.get("details") if isinstance(event.get("details"), dict) else {},
                    ip_address=str(event["ip_address"]) if event.get("ip_address") else None,
                    message=str(event["message"]) if event.get("message") else None,
                )
            )
            await session.commit()
