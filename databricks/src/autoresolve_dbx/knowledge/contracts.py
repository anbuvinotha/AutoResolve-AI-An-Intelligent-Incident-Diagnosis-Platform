"""Knowledge base sources, approval rules, and article identity."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

SOURCE_TYPES: Final[frozenset[str]] = frozenset(
    {"historical_rca", "approved_doc", "feedback"}
)

# RCA rows eligible for automatic promotion to approved=true
APPROVED_RCA_SOURCES: Final[frozenset[str]] = frozenset(
    {"engineer", "promoted_diagnosis"}
)

# system_draft may become unapproved candidates when thresholds met
DEFAULT_MIN_RCA_CONFIDENCE: Final[float] = 0.55


@dataclass(frozen=True, slots=True)
class KnowledgeIngestConfig:
    """Configuration for knowledge base curation/ingest."""

    env: str
    min_rca_confidence: float = DEFAULT_MIN_RCA_CONFIDENCE
    include_system_draft_candidates: bool = True
    include_feedback_candidates: bool = True
    auto_approve_engineer_rca: bool = True
    auto_approve_docs: bool = True
    # Feedback is never auto-approved in v1 (architecture closed-loop).
    auto_approve_feedback: bool = False

    def __post_init__(self) -> None:
        if not 0 <= self.min_rca_confidence <= 1:
            raise ValueError("min_rca_confidence must be between 0 and 1")
        if self.auto_approve_feedback:
            raise ValueError(
                "auto_approve_feedback must remain False in v1 (approval-gated feedback)"
            )
