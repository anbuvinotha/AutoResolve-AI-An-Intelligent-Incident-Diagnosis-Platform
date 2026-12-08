#!/usr/bin/env python3
"""Print a Phase 22 pre-flight deploy checklist (offline)."""

from __future__ import annotations

CHECKS = [
    "CI green (ci-ok) on the release commit/tag",
    "Secrets present for target env (docs/ops/environment-matrix.md)",
    "JWT_SECRET_KEY is not the Compose default",
    "Alembic plan reviewed (docs/engineering/migrations.md)",
    "Previous image tag recorded for rollback",
    "Databricks jobs paused until DDL/grants verified",
    "CORS_ORIGINS matches the UI origin(s)",
    "Post-deploy smoke planned (infra/scripts/smoke-api.py)",
]


def main() -> int:
    print("AutoResolve AI — deploy pre-flight")
    for i, item in enumerate(CHECKS, start=1):
        print(f"  [ ] {i}. {item}")
    print("Hub: docs/engineering/deployment-phase22.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
