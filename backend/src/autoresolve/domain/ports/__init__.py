"""Outbound ports (interfaces) consumed by application services.

Adapters live under ``autoresolve.infrastructure``. See architecture §6.1.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class IncidentReadPort(Protocol):
    """Read incident summaries from Gold via SQL Warehouse."""

    async def get_by_id(self, incident_id: str) -> dict[str, object] | None:
        """Return a single incident or None."""

    async def list_incidents(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, object]]:
        """Return a page of incidents."""


@runtime_checkable
class DiagnosisRepository(Protocol):
    """Persist and load diagnosis requests/results (PostgreSQL SoR)."""

    async def create_request(self, payload: dict[str, object]) -> str:
        """Insert queued diagnosis request; return diagnosis_id."""

    async def get(self, diagnosis_id: str) -> dict[str, object] | None:
        """Load diagnosis by id."""

    async def update_result(self, diagnosis_id: str, payload: dict[str, object]) -> None:
        """Update status/result fields."""


@runtime_checkable
class RetrieverPort(Protocol):
    """Vector Search similarity retrieval."""

    async def search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        filters: dict[str, object] | None = None,
    ) -> list[dict[str, object]]:
        """Return ranked documents with metadata."""


@runtime_checkable
class LlmDiagnosisPort(Protocol):
    """Model Serving structured diagnosis generation."""

    async def generate(self, prompt_payload: dict[str, object]) -> dict[str, object]:
        """Return structured diagnosis fields from the LLM."""


@runtime_checkable
class FeedbackRepository(Protocol):
    """Engineer feedback persistence."""

    async def create(self, payload: dict[str, object]) -> str:
        """Insert feedback; return feedback_id."""

    async def get(self, feedback_id: str) -> dict[str, object] | None:
        """Load one feedback row."""

    async def list_feedback(
        self,
        *,
        incident_id: str | None = None,
        diagnosis_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, object]]:
        """List feedback with optional filters."""

    async def list_unsynced(self, *, limit: int = 500) -> list[dict[str, object]]:
        """Rows not yet synced to Gold."""

    async def mark_synced(self, feedback_ids: list[str], *, synced_at: object | None = None) -> int:
        """Mark feedback rows as synced; return count updated."""


@runtime_checkable
class UserRepository(Protocol):
    """User and role persistence."""

    async def get_by_email(self, email: str) -> dict[str, object] | None:
        """Load user by email."""


@runtime_checkable
class AuditPort(Protocol):
    """Append-only audit events."""

    async def record(self, event: dict[str, object]) -> None:
        """Persist an audit event."""


@runtime_checkable
class MlflowPort(Protocol):
    """MLflow run tracking for diagnoses (+ optional registry methods)."""

    async def start_run(self, tags: dict[str, str]) -> str | None:
        """Start a run; return run id or None if unavailable."""

    async def log_params(self, run_id: str, params: dict[str, str]) -> None:
        """Log parameters for a run."""

    async def log_metrics(self, run_id: str, metrics: dict[str, float]) -> None:
        """Log numeric metrics for a run."""

    async def end_run(self, run_id: str, *, status: str = "FINISHED") -> None:
        """End a run."""

    async def register_model_version(
        self,
        *,
        name: str,
        version_label: str,
        source_run_id: str | None = None,
        tags: dict[str, str] | None = None,
        description: str | None = None,
    ) -> dict[str, object]:
        """Register a prompt/model version in the Model Registry."""

    async def promote_model_version(
        self,
        *,
        name: str,
        version: str,
        stage: str,
        archive_existing: bool = True,
    ) -> dict[str, object]:
        """Transition a registered version to Staging/Production/Archived."""

    async def list_model_versions(self, name: str | None = None) -> list[dict[str, object]]:
        """List registered model versions."""
