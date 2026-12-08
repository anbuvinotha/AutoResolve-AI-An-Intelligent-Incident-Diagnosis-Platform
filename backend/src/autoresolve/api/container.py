"""Application container — wires ports/adapters for the API process."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from autoresolve.application.services.auth import AuthService
from autoresolve.application.services.diagnosis import DiagnosisService
from autoresolve.application.services.feedback import FeedbackService
from autoresolve.application.services.incidents import DiagnosisOrchestrator, IncidentService
from autoresolve.application.services.mlflow_registry import MlflowRegistryService
from autoresolve.application.services.rag import RagService
from autoresolve.application.workers.diagnosis_worker import DiagnosisWorker
from autoresolve.core.config import Settings
from autoresolve.infrastructure.databricks.incidents import build_incident_reader
from autoresolve.infrastructure.db.session import (
    create_engine,
    create_session_factory,
    init_db_schema,
)
from autoresolve.infrastructure.llm import build_llm_client
from autoresolve.infrastructure.mlflow_tracking import build_mlflow_tracker
from autoresolve.infrastructure.repositories import (
    InMemoryDiagnosisRepository,
    SqlAlchemyDiagnosisRepository,
)
from autoresolve.infrastructure.repositories.feedback_memory import InMemoryFeedbackRepository
from autoresolve.infrastructure.repositories.feedback_sql import SqlAlchemyFeedbackRepository
from autoresolve.infrastructure.repositories.users_memory import (
    InMemoryAuditStore,
    InMemoryRefreshTokenStore,
    InMemoryUserRepository,
)
from autoresolve.infrastructure.repositories.users_sql import (
    SqlAlchemyAuditStore,
    SqlAlchemyRefreshTokenStore,
    SqlAlchemyUserRepository,
)
from autoresolve.infrastructure.vector import VectorSearchRetriever

logger = logging.getLogger(__name__)


@dataclass
class AppContainer:
    settings: Settings
    incident_service: IncidentService
    diagnosis_orchestrator: DiagnosisOrchestrator
    worker: DiagnosisWorker
    diagnosis_repo: Any
    auth_service: AuthService
    user_repo: Any
    feedback_service: FeedbackService
    feedback_repo: Any
    mlflow_registry: MlflowRegistryService
    mlflow_tracker: Any = None
    engine: AsyncEngine | None = None
    session_factory: async_sessionmaker[AsyncSession] | None = None

    async def startup(self) -> None:
        if self.engine is not None:
            await init_db_schema(self.engine)
        seed = getattr(self.user_repo, "seed_defaults", None)
        if callable(seed):
            await seed()
        await self.worker.start()

    async def shutdown(self) -> None:
        await self.worker.stop()
        if self.engine is not None:
            await self.engine.dispose()


class _FakeRetriever:
    """Deterministic retriever for offline API when Vector Search is unavailable."""

    async def search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        filters: dict[str, object] | None = None,
    ) -> list[dict[str, object]]:
        service = "unknown"
        env = None
        if isinstance(filters, dict):
            if filters.get("service_id"):
                service = str(filters["service_id"])
            env = filters.get("environment")
        return [
            {
                "doc_id": f"seed-{service}",
                "score": 0.72,
                "text": (
                    f"Seed guidance for {service}: check recent deploy and dependency health."
                ),
                "metadata": {
                    "source_type": "knowledge_base",
                    "source_id": "seed",
                    "chunk_index": 0,
                    "service_id": service,
                    "environment": env,
                },
            }
        ]


def _build_retriever(settings: Settings) -> Any:
    if (settings.vector_backend or "auto").strip().lower() == "memory":
        return _FakeRetriever()
    try:
        return VectorSearchRetriever.from_settings(settings)
    except Exception as exc:
        logger.warning("vector_retriever_fallback reason=%s", exc)
        return _FakeRetriever()


def _use_memory_persistence(settings: Settings) -> bool:
    backend = (settings.persistence_backend or "auto").strip().lower()
    if backend == "memory":
        return True
    if backend == "sql":
        return False
    return settings.app_env in {"local", "test"}


def build_container(settings: Settings) -> AppContainer:
    """Compose application services from settings."""

    incident_reader = build_incident_reader(settings)
    incident_service = IncidentService(incident_reader)

    engine: AsyncEngine | None = None
    session_factory: async_sessionmaker[AsyncSession] | None = None
    if _use_memory_persistence(settings):
        diagnosis_repo: Any = InMemoryDiagnosisRepository()
        user_repo: Any = InMemoryUserRepository()
        refresh_store: Any = InMemoryRefreshTokenStore()
        audit_store: Any = InMemoryAuditStore()
        feedback_repo: Any = InMemoryFeedbackRepository()
        logger.info("persistence_backend=memory")
    else:
        engine = create_engine(settings)
        session_factory = create_session_factory(engine)
        diagnosis_repo = SqlAlchemyDiagnosisRepository(session_factory)
        user_repo = SqlAlchemyUserRepository(session_factory)
        refresh_store = SqlAlchemyRefreshTokenStore(session_factory)
        audit_store = SqlAlchemyAuditStore(session_factory)
        feedback_repo = SqlAlchemyFeedbackRepository(session_factory)
        logger.info("persistence_backend=sql")

    auth_service = AuthService(
        settings=settings,
        users=user_repo,
        refresh_tokens=refresh_store,
        audit=audit_store,
    )
    feedback_service = FeedbackService(
        repository=feedback_repo,
        incidents=incident_service,
        diagnoses=diagnosis_repo,
        audit=audit_store,
    )

    retriever = _build_retriever(settings)
    rag = RagService(retriever)
    llm = build_llm_client(settings)
    mlflow_tracker = build_mlflow_tracker(settings)
    diagnosis_service = DiagnosisService(
        rag,
        llm,
        mlflow=mlflow_tracker,
        prompt_version=settings.diagnosis_prompt_version,
    )
    mlflow_registry = MlflowRegistryService(
        mlflow_tracker,
        default_model_name=settings.mlflow_registered_model,
    )
    worker = DiagnosisWorker(
        repository=diagnosis_repo,
        diagnosis_service=diagnosis_service,
        incident_service=incident_service,
        max_workers=settings.diagnosis_max_workers,
    )
    orchestrator = DiagnosisOrchestrator(
        incidents=incident_service,
        repository=diagnosis_repo,
        enqueue=worker,
    )
    return AppContainer(
        settings=settings,
        incident_service=incident_service,
        diagnosis_orchestrator=orchestrator,
        worker=worker,
        diagnosis_repo=diagnosis_repo,
        auth_service=auth_service,
        user_repo=user_repo,
        feedback_service=feedback_service,
        feedback_repo=feedback_repo,
        mlflow_registry=mlflow_registry,
        mlflow_tracker=mlflow_tracker,
        engine=engine,
        session_factory=session_factory,
    )
