"""API smoke flow: health → login → list incidents (offline TestClient)."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
BACKEND_SRC = ROOT / "backend" / "src"
DBX_SRC = ROOT / "databricks" / "src"
for path in (BACKEND_SRC, DBX_SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from autoresolve.api.main import create_app
from autoresolve.core.config import Settings


def test_smoke_health_login_incidents() -> None:
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=True,
        PERSISTENCE_BACKEND="memory",
        INCIDENT_BACKEND="memory",
        VECTOR_BACKEND="memory",
        LLM_BACKEND="heuristic",
        JWT_SECRET_KEY="smoke-test-secret",
        MLFLOW_BACKEND="off",
        DIAGNOSIS_MAX_WORKERS=1,
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/health/live").json()["status"] == "ok"
        assert client.get("/health/ready").json()["status"] == "ok"
        metrics = client.get("/metrics")
        assert metrics.status_code == 200
        assert b"autoresolve_http_requests_total" in metrics.content

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "viewer@autoresolve.example.com", "password": "ChangeMeView!"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        listed = client.get(
            "/api/v1/incidents",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert listed.status_code == 200
        assert len(listed.json()["items"]) >= 1
