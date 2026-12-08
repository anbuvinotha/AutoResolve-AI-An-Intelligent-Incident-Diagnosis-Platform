"""Observability metrics and middleware tests (Phase 17)."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from autoresolve.api.main import create_app
from autoresolve.core.config import Settings
from autoresolve.core.metrics import normalize_path, observe_http, render_metrics


def _client() -> TestClient:
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=True,
        PERSISTENCE_BACKEND="memory",
        INCIDENT_BACKEND="memory",
        VECTOR_BACKEND="memory",
        LLM_BACKEND="heuristic",
        JWT_SECRET_KEY="test-secret-key-phase17",
        METRICS_ENABLED=True,
        DIAGNOSIS_MAX_WORKERS=2,
    )
    return TestClient(create_app(settings))


def test_normalize_path_collapses_ids() -> None:
    assert (
        normalize_path("/api/v1/incidents/550e8400-e29b-41d4-a716-446655440000/diagnosis")
        == "/api/v1/incidents/:id/diagnosis"
    )


def test_metrics_endpoint_exposes_prometheus() -> None:
    observe_http(method="GET", path="/api/v1/incidents", status=200, duration_seconds=0.01)
    with _client() as client:
        response = client.get("/metrics")
    assert response.status_code == 200
    body = response.text
    assert "autoresolve_http_requests_total" in body
    assert "autoresolve_http_request_duration_seconds" in body


def test_access_log_binds_request_id_header() -> None:
    with _client() as client:
        response = client.get("/health/live", headers={"X-Request-Id": "req-phase17"})
    assert response.status_code == 200
    assert response.headers.get("X-Request-Id") == "req-phase17"


def test_ready_includes_checks() -> None:
    with _client() as client:
        response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "checks" in body
    assert body["checks"]["container"] == "ok"


def test_diagnosis_metrics_recorded() -> None:
    with _client() as client:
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
        deadline = time.time() + 10
        while time.time() < deadline:
            poll = client.get(
                f"/api/v1/incidents/{incident_id}/diagnosis/{diagnosis_id}",
                headers=headers,
            )
            if poll.json()["status"] in {"succeeded", "failed"}:
                break
            time.sleep(0.05)
        metrics = client.get("/metrics").text
    assert "autoresolve_diagnosis_runs_total" in metrics
    assert "autoresolve_rag_retrievals_total" in metrics


def test_render_metrics_bytes() -> None:
    payload, content_type = render_metrics()
    assert b"autoresolve_" in payload
    assert "text/plain" in content_type
