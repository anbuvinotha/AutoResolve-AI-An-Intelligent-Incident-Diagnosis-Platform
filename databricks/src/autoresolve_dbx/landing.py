"""Landing path conventions for Auto Loader sources."""

from __future__ import annotations

from autoresolve_dbx.naming import volume_path
from autoresolve_dbx.uc_ddl import LANDING_SUBDIRS


def landing_root(env: str) -> str:
    """Return the root landing volume path."""

    return volume_path(env, "bronze", "landing")


def landing_source_path(env: str, source: str) -> str:
    """Return landing path for a telemetry source domain."""

    source_norm = source.strip().lower()
    if source_norm not in LANDING_SUBDIRS:
        raise ValueError(f"unsupported landing source '{source}'; allowed={list(LANDING_SUBDIRS)}")
    return volume_path(env, "bronze", "landing", source_norm)


def quarantine_path(env: str, *parts: str) -> str:
    """Return quarantine volume path."""

    return volume_path(env, "bronze", "quarantine", *parts)


def all_landing_paths(env: str) -> dict[str, str]:
    """Map source domain → landing path."""

    return {name: landing_source_path(env, name) for name in LANDING_SUBDIRS}
