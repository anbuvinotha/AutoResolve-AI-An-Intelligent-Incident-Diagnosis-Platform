"""Unit tests for Phase 3 structural scaffold."""

from __future__ import annotations

from fastapi.testclient import TestClient

from autoresolve import __version__
from autoresolve.api.main import create_app
from autoresolve.core.config import Settings, get_settings
from autoresolve.core.errors import NotFoundError
from autoresolve.domain import ports


def test_package_version() -> None:
    assert __version__ == "0.6.0"


def test_settings_defaults() -> None:
    get_settings.cache_clear()
    settings = Settings()
    assert settings.api_prefix == "/api/v1"
    assert settings.diagnosis_max_workers >= 1
    get_settings.cache_clear()


def test_not_found_error_code() -> None:
    err = NotFoundError()
    assert err.code == "not_found"


def test_ports_module_exports_protocols() -> None:
    assert hasattr(ports, "IncidentReadPort")
    assert hasattr(ports, "DiagnosisRepository")
    assert hasattr(ports, "RetrieverPort")
    assert hasattr(ports, "LlmDiagnosisPort")


def test_health_live() -> None:
    client = TestClient(create_app())
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_ready() -> None:
    client = TestClient(create_app())
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
