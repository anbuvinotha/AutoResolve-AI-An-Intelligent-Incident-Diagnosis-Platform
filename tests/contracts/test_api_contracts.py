"""Cross-repo API contract tests (OpenAPI + diagnosis envelope)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
BACKEND_SRC = ROOT / "backend" / "src"
DBX_SRC = ROOT / "databricks" / "src"
for path in (BACKEND_SRC, DBX_SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from autoresolve.api.main import create_app
from autoresolve.core.config import Settings

REQUIRED_OPENAPI_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/incidents",
    "/api/v1/feedback",
    "/api/v1/admin/mlflow/models",
    "/health/live",
    "/health/ready",
    "/metrics",
}

DIAGNOSIS_SUCCEEDED_FIELDS = {
    "incident_id",
    "diagnosis_id",
    "status",
    "root_cause_hypothesis",
    "confidence",
    "evidence",
    "recommended_actions",
    "model_version",
    "prompt_version",
    "retriever_version",
}


@pytest.fixture()
def client() -> TestClient:
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=True,
        PERSISTENCE_BACKEND="memory",
        INCIDENT_BACKEND="memory",
        VECTOR_BACKEND="memory",
        LLM_BACKEND="heuristic",
        JWT_SECRET_KEY="contract-test-secret",
        MLFLOW_BACKEND="memory",
        DIAGNOSIS_MAX_WORKERS=2,
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_openapi_documents_core_paths(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = set(response.json()["paths"])
    missing = REQUIRED_OPENAPI_PATHS - paths
    assert not missing, f"OpenAPI missing paths: {sorted(missing)}"


def test_error_envelope_shape(client: TestClient) -> None:
    response = client.get("/api/v1/incidents")
    assert response.status_code in {401, 403}
    body = response.json()
    assert "code" in body
    assert "message" in body
    assert "request_id" in body


def test_diagnosis_contract_fields(client: TestClient) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "engineer@autoresolve.example.com", "password": "ChangeMeEng!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    incident_id = client.get("/api/v1/incidents", headers=headers).json()["items"][0][
        "incident_id"
    ]
    queued = client.post(f"/api/v1/incidents/{incident_id}/diagnosis", headers=headers)
    assert queued.status_code == 202
    diagnosis_id = queued.json()["diagnosis_id"]

    import time

    deadline = time.time() + 10
    body = None
    while time.time() < deadline:
        poll = client.get(
            f"/api/v1/incidents/{incident_id}/diagnosis/{diagnosis_id}",
            headers=headers,
        )
        body = poll.json()
        if body["status"] in {"succeeded", "failed"}:
            break
        time.sleep(0.05)

    assert body is not None
    assert body["status"] == "succeeded"
    missing = DIAGNOSIS_SUCCEEDED_FIELDS - set(body)
    assert not missing, f"diagnosis missing fields: {sorted(missing)}"
    assert isinstance(body["evidence"], list)
    assert isinstance(body["recommended_actions"], list)
