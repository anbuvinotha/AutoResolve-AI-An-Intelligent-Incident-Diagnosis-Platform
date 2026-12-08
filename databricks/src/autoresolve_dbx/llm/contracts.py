"""LLM diagnosis contracts — versions and structured output keys."""

from __future__ import annotations

from typing import Final

PROMPT_VERSION: Final[str] = "diagnosis-prompt-v1"
DEFAULT_MODEL_VERSION: Final[str] = "offline-heuristic-v1"

DIAGNOSIS_STATUSES: Final[frozenset[str]] = frozenset(
    {"queued", "running", "succeeded", "failed"}
)

# Keys the Model Serving endpoint MUST return (JSON object).
REQUIRED_LLM_FIELDS: Final[tuple[str, ...]] = (
    "root_cause_hypothesis",
    "confidence",
    "recommended_actions",
)

OPTIONAL_LLM_FIELDS: Final[tuple[str, ...]] = (
    "similar_incidents",
    "evidence",
    "notes",
)
