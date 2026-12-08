"""Shared pytest fixtures for AutoResolve API tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from autoresolve.api.main import create_app
from autoresolve.core.config import Settings


def make_test_settings(**overrides: object) -> Settings:
    """Build Settings for offline memory-backed API tests."""

    base: dict[str, object] = {
        "APP_ENV": "test",
        "APP_DEBUG": True,
        "PERSISTENCE_BACKEND": "memory",
        "INCIDENT_BACKEND": "memory",
        "VECTOR_BACKEND": "memory",
        "LLM_BACKEND": "heuristic",
        "JWT_SECRET_KEY": "test-secret-key-phase21",
        "MLFLOW_BACKEND": "memory",
        "METRICS_ENABLED": True,
        "DIAGNOSIS_MAX_WORKERS": 2,
    }
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


@pytest.fixture()
def api_settings() -> Settings:
    return make_test_settings()


@pytest.fixture()
def client(api_settings: Settings) -> TestClient:
    with TestClient(create_app(api_settings)) as test_client:
        yield test_client


def auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}
