#!/usr/bin/env python3
"""Validate Compose stack definition without requiring a Docker daemon build.

Checks that required Phase 19 artifacts exist and that compose YAML declares
postgres, api, and frontend services.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "infra" / "compose" / "docker-compose.yml"
REQUIRED = [
    COMPOSE,
    ROOT / "infra" / "compose" / ".env.compose",
    ROOT / "infra" / "docker" / "Dockerfile.api",
    ROOT / "infra" / "docker" / "Dockerfile.frontend",
    ROOT / "infra" / "docker" / "nginx.frontend.conf",
    ROOT / "infra" / "scripts" / "api-entrypoint.sh",
]


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in REQUIRED if not p.is_file()]
    if missing:
        print("missing artifacts:", ", ".join(missing), file=sys.stderr)
        return 1

    text = COMPOSE.read_text(encoding="utf-8")
    for service in ("postgres:", "api:", "frontend:"):
        if service not in text:
            print(f"compose missing service block for {service[:-1]}", file=sys.stderr)
            return 1
    for needle in ("PERSISTENCE_BACKEND: sql", "Dockerfile.api", "Dockerfile.frontend"):
        if needle not in text:
            print(f"compose missing expected fragment: {needle}", file=sys.stderr)
            return 1

    print("compose stack definition OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
