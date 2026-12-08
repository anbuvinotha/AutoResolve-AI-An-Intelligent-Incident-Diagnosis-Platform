"""SQL persistence smoke (offline) — uses aiosqlite when Postgres is unavailable."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from autoresolve.api.main import create_app
from autoresolve.core.config import Settings


@pytest.mark.integration
def test_sql_persistence_login_and_ready(tmp_path) -> None:  # type: ignore[no-untyped-def]
    db_path = tmp_path / "autoresolve_phase21.db"
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=True,
        PERSISTENCE_BACKEND="sql",
        DATABASE_URL=f"sqlite+aiosqlite:///{db_path.as_posix()}",
        INCIDENT_BACKEND="memory",
        VECTOR_BACKEND="memory",
        LLM_BACKEND="heuristic",
        JWT_SECRET_KEY="test-secret-sql-phase21",
        MLFLOW_BACKEND="memory",
        DIAGNOSIS_MAX_WORKERS=1,
    )
    with TestClient(create_app(settings)) as client:
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json()["status"] == "ok"
        assert ready.json()["checks"]["database"] == "ok"

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@autoresolve.example.com", "password": "ChangeMeAdmin!"},
        )
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["role"] == "admin"
