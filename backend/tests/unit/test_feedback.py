"""Feedback API tests (Phase 16)."""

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
        JWT_SECRET_KEY="test-secret-key-phase16",
        DIAGNOSIS_MAX_WORKERS=2,
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


def _auth(client: TestClient, email: str, password: str) -> dict[str, str]:
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _wait_diagnosis(client: TestClient, headers: dict[str, str], incident_id: str) -> str:
    queued = client.post(f"/api/v1/incidents/{incident_id}/diagnosis", headers=headers)
    assert queued.status_code == 202
    diagnosis_id = queued.json()["diagnosis_id"]
    deadline = time.time() + 10
    while time.time() < deadline:
        poll = client.get(
            f"/api/v1/incidents/{incident_id}/diagnosis/{diagnosis_id}",
            headers=headers,
        )
        assert poll.status_code == 200
        if poll.json()["status"] in {"succeeded", "failed"}:
            return diagnosis_id
        time.sleep(0.05)
    raise AssertionError("diagnosis did not complete")


def test_submit_and_list_feedback(client: TestClient) -> None:
    eng = _auth(client, "engineer@autoresolve.example.com", "ChangeMeEng!")
    incident_id = client.get("/api/v1/incidents", headers=eng).json()["items"][0]["incident_id"]
    diagnosis_id = _wait_diagnosis(client, eng, incident_id)

    created = client.post(
        "/api/v1/feedback",
        headers=eng,
        json={
            "incident_id": incident_id,
            "diagnosis_id": diagnosis_id,
            "rating": "agree",
            "corrected_root_cause": "DB pool exhaustion after deploy",
            "notes": "Confirmed via metrics",
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["rating"] == "agree"
    assert body["synced_at"] is None
    assert body["service_id"]  # enriched from incident
    incident = client.get(f"/api/v1/incidents/{incident_id}", headers=eng).json()
    assert body["service_id"] == incident["service_id"]
    assert body["environment"] == incident["environment"]

    listed = client.get(
        f"/api/v1/feedback?incident_id={incident_id}",
        headers=eng,
    )
    assert listed.status_code == 200
    assert any(i["feedback_id"] == body["feedback_id"] for i in listed.json()["items"])


def test_viewer_cannot_submit_feedback(client: TestClient) -> None:
    eng = _auth(client, "engineer@autoresolve.example.com", "ChangeMeEng!")
    viewer = _auth(client, "viewer@autoresolve.example.com", "ChangeMeView!")
    incident_id = client.get("/api/v1/incidents", headers=eng).json()["items"][0]["incident_id"]
    diagnosis_id = _wait_diagnosis(client, eng, incident_id)

    response = client.post(
        "/api/v1/feedback",
        headers=viewer,
        json={
            "incident_id": incident_id,
            "diagnosis_id": diagnosis_id,
            "rating": "disagree",
        },
    )
    assert response.status_code == 403


def test_admin_unsynced_and_mark_synced(client: TestClient) -> None:
    eng = _auth(client, "engineer@autoresolve.example.com", "ChangeMeEng!")
    admin = _auth(client, "admin@autoresolve.example.com", "ChangeMeAdmin!")
    incident_id = client.get("/api/v1/incidents", headers=eng).json()["items"][0]["incident_id"]
    diagnosis_id = _wait_diagnosis(client, eng, incident_id)
    created = client.post(
        "/api/v1/feedback",
        headers=eng,
        json={
            "incident_id": incident_id,
            "diagnosis_id": diagnosis_id,
            "rating": "partial",
            "corrected_root_cause": "Cache stampede",
        },
    ).json()

    unsynced = client.get("/api/v1/feedback/unsynced", headers=admin)
    assert unsynced.status_code == 200
    ids = [i["feedback_id"] for i in unsynced.json()["items"]]
    assert created["feedback_id"] in ids

    marked = client.post(
        "/api/v1/feedback/mark-synced",
        headers=admin,
        json={"feedback_ids": [created["feedback_id"]]},
    )
    assert marked.status_code == 200
    assert marked.json()["marked"] == 1

    unsynced_after = client.get("/api/v1/feedback/unsynced", headers=admin)
    assert created["feedback_id"] not in [i["feedback_id"] for i in unsynced_after.json()["items"]]


def test_invalid_rating_rejected(client: TestClient) -> None:
    eng = _auth(client, "engineer@autoresolve.example.com", "ChangeMeEng!")
    incident_id = client.get("/api/v1/incidents", headers=eng).json()["items"][0]["incident_id"]
    diagnosis_id = _wait_diagnosis(client, eng, incident_id)
    response = client.post(
        "/api/v1/feedback",
        headers=eng,
        json={
            "incident_id": incident_id,
            "diagnosis_id": diagnosis_id,
            "rating": "up",
        },
    )
    assert response.status_code == 400
