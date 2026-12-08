"""API tests for incidents and async diagnosis (Phase 13+15)."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from autoresolve.api.main import create_app
from autoresolve.core.config import Settings


@pytest.fixture()
def client() -> TestClient:
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=True,
        PERSISTENCE_BACKEND="memory",
        INCIDENT_BACKEND="memory",
        VECTOR_BACKEND="memory",
        LLM_BACKEND="heuristic",
        DIAGNOSIS_MAX_WORKERS=2,
        JWT_SECRET_KEY="test-secret-key-phase15",
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    body = response.json()
    return {
        "Authorization": f"Bearer {body['access_token']}",
        "refresh_token": body["refresh_token"],
    }


@pytest.fixture()
def engineer_headers(client: TestClient) -> dict[str, str]:
    tokens = _login(client, "engineer@autoresolve.example.com", "ChangeMeEng!")
    return {"Authorization": tokens["Authorization"]}


@pytest.fixture()
def viewer_headers(client: TestClient) -> dict[str, str]:
    tokens = _login(client, "viewer@autoresolve.example.com", "ChangeMeView!")
    return {"Authorization": tokens["Authorization"]}


def test_list_and_get_incidents(client: TestClient, engineer_headers: dict[str, str]) -> None:
    listed = client.get("/api/v1/incidents", headers=engineer_headers)
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert len(items) >= 1
    incident_id = items[0]["incident_id"]
    detail = client.get(f"/api/v1/incidents/{incident_id}", headers=engineer_headers)
    assert detail.status_code == 200
    assert detail.json()["incident_id"] == incident_id


def test_incident_requires_auth(client: TestClient) -> None:
    response = client.get("/api/v1/incidents")
    assert response.status_code == 401


def test_incident_not_found(client: TestClient, engineer_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/incidents/does-not-exist", headers=engineer_headers)
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == "not_found"
    assert body["request_id"]


def test_viewer_cannot_queue_diagnosis(client: TestClient, viewer_headers: dict[str, str]) -> None:
    incident_id = client.get("/api/v1/incidents", headers=viewer_headers).json()["items"][0][
        "incident_id"
    ]
    response = client.post(
        f"/api/v1/incidents/{incident_id}/diagnosis",
        headers=viewer_headers,
    )
    assert response.status_code == 403


def test_async_diagnosis_flow(client: TestClient, engineer_headers: dict[str, str]) -> None:
    incident_id = client.get("/api/v1/incidents", headers=engineer_headers).json()["items"][0][
        "incident_id"
    ]
    queued = client.post(
        f"/api/v1/incidents/{incident_id}/diagnosis",
        headers={**engineer_headers, "Idempotency-Key": "test-key-1"},
    )
    assert queued.status_code == 202
    diagnosis_id = queued.json()["diagnosis_id"]
    assert queued.json()["status"] in {"queued", "running", "succeeded"}

    again = client.post(
        f"/api/v1/incidents/{incident_id}/diagnosis",
        headers={**engineer_headers, "Idempotency-Key": "test-key-1"},
    )
    assert again.status_code == 202
    assert again.json()["diagnosis_id"] == diagnosis_id

    deadline = time.time() + 10
    status = "queued"
    payload: dict = {}
    poll = None
    while time.time() < deadline:
        poll = client.get(
            f"/api/v1/incidents/{incident_id}/diagnosis/{diagnosis_id}",
            headers=engineer_headers,
        )
        assert poll.status_code == 200
        payload = poll.json()
        status = payload["status"]
        if status in {"succeeded", "failed"}:
            break
        time.sleep(0.05)

    assert status == "succeeded", payload
    assert payload.get("root_cause_hypothesis")
    assert payload.get("prompt_version")
    assert poll is not None
    assert "X-Request-Id" in poll.headers

    listed = client.get(f"/api/v1/incidents/{incident_id}/diagnosis", headers=engineer_headers)
    assert listed.status_code == 200
    assert any(i["diagnosis_id"] == diagnosis_id for i in listed.json()["items"])


def test_openapi_available(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/incidents" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/feedback" in paths
    assert "/api/v1/feedback/unsynced" in paths
    assert "/api/v1/feedback/mark-synced" in paths


def test_metrics_in_openapi_or_mounted(client: TestClient) -> None:
    # /metrics is outside OpenAPI tags sometimes but must be reachable
    response = client.get("/metrics")
    assert response.status_code == 200


def test_health_ready(client: TestClient) -> None:
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
