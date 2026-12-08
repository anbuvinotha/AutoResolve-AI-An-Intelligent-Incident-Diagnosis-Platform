"""Auth and RBAC API tests (Phase 15)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from autoresolve.api.main import create_app
from autoresolve.core.config import Settings
from autoresolve.domain.auth import role_at_least


@pytest.fixture()
def client() -> TestClient:
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=True,
        PERSISTENCE_BACKEND="memory",
        INCIDENT_BACKEND="memory",
        VECTOR_BACKEND="memory",
        LLM_BACKEND="heuristic",
        JWT_SECRET_KEY="test-secret-key-phase15",
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


def test_role_ranking() -> None:
    assert role_at_least("engineer", "viewer")
    assert role_at_least("admin", "engineer")
    assert not role_at_least("viewer", "engineer")


def test_login_me_refresh(client: TestClient) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "engineer@autoresolve.example.com", "password": "ChangeMeEng!"},
    )
    assert login.status_code == 200
    body = login.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "engineer"
    access = body["access_token"]
    refresh = body["refresh_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    assert me.json()["email"] == "engineer@autoresolve.example.com"

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]

    # Rotated refresh token should invalidate the previous one.
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert reuse.status_code == 401


def test_login_failure(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "engineer@autoresolve.example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_admin_user_provisioning(client: TestClient) -> None:
    admin = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@autoresolve.example.com", "password": "ChangeMeAdmin!"},
    ).json()
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    created = client.post(
        "/api/v1/admin/users",
        headers=headers,
        json={
            "email": "new.engineer@example.com",
            "password": "SecurePass12",
            "role": "engineer",
            "full_name": "New Engineer",
        },
    )
    assert created.status_code == 201
    assert created.json()["role"] == "engineer"

    listed = client.get("/api/v1/admin/users", headers=headers)
    assert listed.status_code == 200
    emails = {u["email"] for u in listed.json()["items"]}
    assert "new.engineer@example.com" in emails


def test_non_admin_cannot_list_users(client: TestClient) -> None:
    eng = client.post(
        "/api/v1/auth/login",
        json={"email": "engineer@autoresolve.example.com", "password": "ChangeMeEng!"},
    ).json()
    response = client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {eng['access_token']}"},
    )
    assert response.status_code == 403
