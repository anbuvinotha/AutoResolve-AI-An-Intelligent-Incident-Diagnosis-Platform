"""Compile retrieval filters for Databricks Vector Search query APIs."""

from __future__ import annotations

from typing import Any

from autoresolve_dbx.vector_search.contracts import RetrievalFilters, SUPPORTED_FILTER_KEYS


def filters_from_mapping(raw: dict[str, Any] | None) -> RetrievalFilters:
    """Build RetrievalFilters from a plain mapping (API / job params)."""

    data = dict(raw or {})
    unknown = set(data) - SUPPORTED_FILTER_KEYS
    if unknown:
        raise ValueError(f"unsupported filter keys: {sorted(unknown)}")
    return RetrievalFilters(
        service_id=_as_optional_str(data.get("service_id")),
        environment=_as_optional_str(data.get("environment")),
        severity=_as_optional_str(data.get("severity")),
        approved=_as_optional_bool(data.get("approved", True)),
        source_type=_as_optional_str(data.get("source_type")),
        embedding_version=str(data.get("embedding_version") or "v1"),
        incident_id=_as_optional_str(data.get("incident_id")),
    )


def _as_optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _as_optional_bool(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y"}:
        return True
    if text in {"0", "false", "no", "n"}:
        return False
    raise ValueError(f"invalid boolean filter value: {value!r}")


def compile_filters(filters: RetrievalFilters | dict[str, Any] | None) -> dict[str, object]:
    """Return a flat filter dict suitable for Vector Search metadata filters."""

    if filters is None:
        return RetrievalFilters().as_dict()
    if isinstance(filters, RetrievalFilters):
        return filters.as_dict()
    return filters_from_mapping(filters).as_dict()


def compile_filter_expression(filters: RetrievalFilters | dict[str, Any] | None) -> str:
    """Compile a SQL-like filter expression used by some Vector Search clients."""

    compiled = compile_filters(filters)
    parts: list[str] = []
    for key, value in sorted(compiled.items()):
        if isinstance(value, bool):
            parts.append(f"{key} = {str(value).lower()}")
        elif isinstance(value, (int, float)):
            parts.append(f"{key} = {value}")
        else:
            escaped = str(value).replace("'", "\\'")
            parts.append(f"{key} = '{escaped}'")
    return " AND ".join(parts)
