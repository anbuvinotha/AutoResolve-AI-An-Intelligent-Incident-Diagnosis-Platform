"""Authentication domain constants and helpers."""

from __future__ import annotations

from typing import Final

ROLES: Final[tuple[str, ...]] = ("viewer", "engineer", "admin")
ROLE_RANK: Final[dict[str, int]] = {"viewer": 1, "engineer": 2, "admin": 3}


def normalize_role(role: str) -> str:
    value = role.strip().lower()
    if value not in ROLE_RANK:
        raise ValueError(f"invalid role: {role}")
    return value


def role_at_least(role: str, minimum: str) -> bool:
    return ROLE_RANK.get(normalize_role(role), 0) >= ROLE_RANK[normalize_role(minimum)]
