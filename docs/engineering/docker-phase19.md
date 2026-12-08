# Docker & Compose (Phase 19)

**Status:** COMPLETE

## Purpose

Production-grade container images and Compose stack for local/dev parity (FR-O3): **API + PostgreSQL + frontend**, offline-runnable without Databricks.

## Quick start

From the repository root (Docker Desktop / Engine required):

```bash
docker compose -f infra/compose/docker-compose.yml --env-file infra/compose/.env.compose up --build
```

| Service | Host URL |
|---|---|
| Frontend (nginx) | http://localhost:8080 |
| API | http://localhost:8000 |
| Postgres | localhost:5432 |

Health: `GET http://localhost:8000/health/ready`  
Metrics: `GET http://localhost:8000/metrics`

Seed logins (same as Phase 15): `admin@` / `engineer@` / `viewer@autoresolve.example.com`.

Stop / reset volume:

```bash
docker compose -f infra/compose/docker-compose.yml down
# wipe DB:
docker compose -f infra/compose/docker-compose.yml down -v
```

Validate definition without building images:

```bash
python infra/scripts/validate-compose.py
```

## Images

| File | Image | Notes |
|---|---|---|
| `infra/docker/Dockerfile.api` | `autoresolve-api:local` | Python 3.11 multi-stage, non-root, Alembic on start |
| `infra/docker/Dockerfile.frontend` | `autoresolve-frontend:local` | Vite build + nginx; proxies `/api` and `/health` |

Entrypoint: `infra/scripts/api-entrypoint.sh` waits for Postgres TCP, runs `alembic upgrade head`, then `uvicorn`.

## Compose defaults (offline)

- `PERSISTENCE_BACKEND=sql` (required so `APP_ENV=local` does not force memory)
- `INCIDENT_BACKEND=memory`, `VECTOR_BACKEND=memory`, `LLM_BACKEND=heuristic`, `MLFLOW_BACKEND=memory`
- `HEALTH_CHECK_DATABRICKS=false`
- Frontend `VITE_API_BASE_URL` empty → same-origin via nginx

Env template: `infra/compose/.env.compose` (change `JWT_SECRET_KEY` for any shared environment).

## Artifacts

```
infra/
  docker/Dockerfile.api
  docker/Dockerfile.frontend
  docker/nginx.frontend.conf
  compose/docker-compose.yml
  compose/.env.compose
  scripts/api-entrypoint.sh
  scripts/validate-compose.py
.dockerignore                 # build context (repo root)
```

## Out of scope (later phases)

- CI image publish / deploy — Phase 20 builds in CI; Phase 22 documents gated registry push + runbooks  
- Kubernetes / cloud runbooks — Phase 22 covers Compose/VM/webhook promotion; K8s remains optional future  
- Attaching live Databricks/Warehouse inside Compose (optional env overrides only)

## Next

Phase 22 — Deployment. **COMPLETE** — see `deployment-phase22.md`.
