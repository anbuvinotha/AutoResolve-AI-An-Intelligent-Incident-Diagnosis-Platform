#!/usr/bin/env python3
"""HTTP smoke against a running API (Compose or local uvicorn).

Usage:
  python infra/scripts/smoke-api.py
  API_BASE_URL=http://localhost:8000 python infra/scripts/smoke-api.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("API_BASE_URL", "http://localhost:8000").rstrip("/")
EMAIL = os.environ.get("SMOKE_EMAIL", "viewer@autoresolve.example.com")
PASSWORD = os.environ.get("SMOKE_PASSWORD", "ChangeMeView!")


def _get(path: str, headers: dict[str, str] | None = None) -> tuple[int, object]:
    req = urllib.request.Request(f"{BASE}{path}", headers=headers or {})
    with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310
        return resp.status, json.loads(resp.read().decode("utf-8"))


def _post(path: str, payload: dict[str, object]) -> tuple[int, object]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main() -> int:
    try:
        status, live = _get("/health/live")
        assert status == 200 and live.get("status") == "ok"
        status, ready = _get("/health/ready")
        assert status == 200 and ready.get("status") == "ok"
        status, tokens = _post("/api/v1/auth/login", {"email": EMAIL, "password": PASSWORD})
        assert status == 200 and "access_token" in tokens
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        status, incidents = _get("/api/v1/incidents", headers=headers)
        assert status == 200 and isinstance(incidents.get("items"), list)
    except (urllib.error.URLError, urllib.error.HTTPError, AssertionError, KeyError) as exc:
        print(f"SMOKE FAIL against {BASE}: {exc}", file=sys.stderr)
        return 1
    print(f"SMOKE OK against {BASE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
