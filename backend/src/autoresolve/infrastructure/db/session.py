"""Database engine and session helpers."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from autoresolve.core.config import Settings
from autoresolve.infrastructure.db.base import Base


def normalize_async_url(url: str) -> str:
    """Map sync-ish URLs to SQLAlchemy async drivers."""

    if url.startswith("postgresql+psycopg://"):
        return url
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    if url.startswith("sqlite://") and not url.startswith("sqlite+aiosqlite://"):
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    return url


def create_engine(settings: Settings) -> AsyncEngine:
    url = normalize_async_url(settings.database_url)
    connect_args: dict[str, object] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_async_engine(url, future=True, connect_args=connect_args)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db_schema(engine: AsyncEngine) -> None:
    """Create tables (dev/local). Prefer Alembic in shared environments."""

    # Import models so metadata is populated.
    from autoresolve.infrastructure.db import models as _models  # noqa: F401
    from autoresolve.infrastructure.db import models_auth as _models_auth  # noqa: F401
    from autoresolve.infrastructure.db import models_feedback as _models_feedback  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def session_scope(
    factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    session = factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
