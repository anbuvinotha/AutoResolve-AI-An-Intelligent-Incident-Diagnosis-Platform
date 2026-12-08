"""MLflow tracking + registry tests (Phase 18)."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from autoresolve.api.main import create_app
from autoresolve.application.services.diagnosis import DiagnosisService
from autoresolve.application.services.rag import RagService
from autoresolve.core.config import Settings
from autoresolve.domain.entities import DiagnosisIncidentInput
from autoresolve.infrastructure.llm import HeuristicLlmClient
from autoresolve.infrastructure.mlflow_tracking.memory import InMemoryMlflowTracker


class _HitRetriever:
    async def search(self, query_text: str, *, top_k: int = 8, filters=None):  # type: ignore[no-untyped-def]
        return [
            {
                "doc_id": "doc-1",
                "score": 0.9,
                "text": "checkout pool exhaustion after deploy",
                "metadata": {"source_type": "historical_rca", "source_id": "rca-1"},
            }
        ]


@pytest.fixture()
def client() -> TestClient:
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=True,
        PERSISTENCE_BACKEND="memory",
        INCIDENT_BACKEND="memory",
        VECTOR_BACKEND="memory",
        LLM_BACKEND="heuristic",
        JWT_SECRET_KEY="test-secret-key-phase18",
        MLFLOW_BACKEND="memory",
        DIAGNOSIS_MAX_WORKERS=2,
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _auth(client: TestClient, email: str, password: str) -> dict[str, str]:
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_diagnosis_logs_mlflow_run() -> None:
    tracker = InMemoryMlflowTracker()
    service = DiagnosisService(
        RagService(_HitRetriever()),
        HeuristicLlmClient(model_version="offline-heuristic-v1"),
        mlflow=tracker,
        prompt_version="diagnosis-prompt-v1",
    )
    result = await service.diagnose(
        DiagnosisIncidentInput(
            incident_id="inc-1",
            service_id="checkout",
            environment="prod",
            title="latency",
            summary="p99 up",
        )
    )
    assert result["status"] == "succeeded"
    assert result["mlflow_run_id"]
    run = await tracker.get_run(str(result["mlflow_run_id"]))
    assert run is not None
    assert run["status"] == "FINISHED"
    assert run["params"].get("prompt_version") == "diagnosis-prompt-v1"
    assert "confidence" in run["metrics"]


@pytest.mark.asyncio
async def test_diagnosis_survives_mlflow_failure() -> None:
    class BoomTracker(InMemoryMlflowTracker):
        async def start_run(self, tags: dict[str, str]) -> str | None:
            raise RuntimeError("mlflow down")

    service = DiagnosisService(
        RagService(_HitRetriever()),
        HeuristicLlmClient(model_version="offline-heuristic-v1"),
        mlflow=BoomTracker(),
    )
    result = await service.diagnose(
        DiagnosisIncidentInput(
            incident_id="inc-2",
            service_id="checkout",
            environment="prod",
            title="error",
        )
    )
    assert result["status"] == "succeeded"
    assert result["mlflow_run_id"] is None


def test_register_and_promote_via_admin_api(client: TestClient) -> None:
    admin = _auth(client, "admin@autoresolve.example.com", "ChangeMeAdmin!")
    created = client.post(
        "/api/v1/admin/mlflow/models/register",
        headers=admin,
        json={
            "version_label": "diagnosis-prompt-v2",
            "description": "candidate prompt",
            "tags": {"prompt_version": "diagnosis-prompt-v2"},
        },
    )
    assert created.status_code == 201, created.text
    version = created.json()["version"]

    promoted = client.post(
        "/api/v1/admin/mlflow/models/promote",
        headers=admin,
        json={"version": version, "stage": "Staging"},
    )
    assert promoted.status_code == 200, promoted.text
    assert promoted.json()["current_stage"] == "Staging"

    listed = client.get("/api/v1/admin/mlflow/models", headers=admin)
    assert listed.status_code == 200
    assert any(i["version"] == version for i in listed.json()["items"])


def test_viewer_cannot_register_model(client: TestClient) -> None:
    viewer = _auth(client, "viewer@autoresolve.example.com", "ChangeMeView!")
    response = client.post(
        "/api/v1/admin/mlflow/models/register",
        headers=viewer,
        json={"version_label": "x"},
    )
    assert response.status_code == 403


def test_async_diagnosis_persists_mlflow_run_id(client: TestClient) -> None:
    eng = _auth(client, "engineer@autoresolve.example.com", "ChangeMeEng!")
    incident_id = client.get("/api/v1/incidents", headers=eng).json()["items"][0]["incident_id"]
    queued = client.post(f"/api/v1/incidents/{incident_id}/diagnosis", headers=eng)
    assert queued.status_code == 202
    diagnosis_id = queued.json()["diagnosis_id"]
    deadline = time.time() + 10
    body = None
    while time.time() < deadline:
        poll = client.get(
            f"/api/v1/incidents/{incident_id}/diagnosis/{diagnosis_id}",
            headers=eng,
        )
        body = poll.json()
        if body["status"] in {"succeeded", "failed"}:
            break
        time.sleep(0.05)
    assert body is not None
    assert body["status"] == "succeeded"
    assert body.get("mlflow_run_id")
