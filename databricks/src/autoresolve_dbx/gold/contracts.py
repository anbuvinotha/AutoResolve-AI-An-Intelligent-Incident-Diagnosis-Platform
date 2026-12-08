"""Gold table names and configuration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

INCIDENT_STATUSES: Final[frozenset[str]] = frozenset({"open", "mitigating", "resolved"})
RCA_SOURCES: Final[frozenset[str]] = frozenset(
    {"system_draft", "engineer", "promoted_diagnosis"}
)

GOLD_TABLES: Final[tuple[str, ...]] = (
    "incident_summary",
    "historical_rca",
    "knowledge_base",
    "engineer_feedback",
)


@dataclass(frozen=True, slots=True)
class GoldPublishConfig:
    """Runtime configuration for Gold publish."""

    env: str
    draft_rca_enabled: bool = True
    min_related_for_draft_confidence_boost: int = 2

    def __post_init__(self) -> None:
        if self.min_related_for_draft_confidence_boost < 0:
            raise ValueError("min_related_for_draft_confidence_boost must be >= 0")


def gold_tables() -> tuple[str, ...]:
    return GOLD_TABLES
