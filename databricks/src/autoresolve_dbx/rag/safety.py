"""Prompt-safety helpers for RAG context packing."""

from __future__ import annotations

import hashlib
import re

# Treat retrieved text as untrusted data; strip common injection / secret patterns.
_INJECTION_PATTERNS = (
    re.compile(r"(?i)\bignore\s+(all\s+)?(previous|prior|above)\s+instructions?\b"),
    re.compile(r"(?i)\bsystem\s*:\s*"),
    re.compile(r"(?i)\bassistant\s*:\s*"),
)
_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*\S+"),
    re.compile(r"(?i)bearer\s+[a-z0-9\-._~+/]+=*"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
)


def sanitize_retrieved_text(text: str) -> str:
    """Neutralize prompt-injection cues and redact obvious secrets."""

    cleaned = text.replace("\x00", " ").strip()
    for pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[filtered]", cleaned)
    for pattern in _SECRET_PATTERNS:
        cleaned = pattern.sub("[redacted]", cleaned)
    return cleaned


def snippet_hash(text: str) -> str:
    """Stable short hash for evidence provenance."""

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def truncate_snippet(text: str, *, max_chars: int) -> str:
    cleaned = sanitize_retrieved_text(text)
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."
