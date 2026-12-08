# Deployment (Phase 22)

**Status:** COMPLETE (offline-complete runbooks + gated CD hooks)  
**Note:** Live registry/workspace apply requires org secrets and is **operator-executed**. This phase does not claim a successful cloud cutover.

## Purpose

Document how to promote AutoResolve AI across environments, migrate PostgreSQL, deploy Databricks lakehouse objects, and roll back safely. Wire GitHub Actions CD hooks behind an explicit enable flag.

## Related docs

| Doc | Role |
|---|---|
| [migrations.md](migrations.md) | Alembic upgrade / verify / policy |
| [rollback.md](rollback.md) | Image, DB, Databricks rollback |
| [../ops/environment-matrix.md](../ops/environment-matrix.md) | Env × backend × secrets matrix |
| [docker-phase19.md](docker-phase19.md) | Local Compose stack |
| [ci-phase20.md](ci-phase20.md) | CI gate + CD stub context |
| [../databricks/workspace-setup.md](../databricks/workspace-setup.md) | UC bootstrap |
| [load-smoke.md](load-smoke.md) | Post-deploy smoke |

## Promotion path

```
local (Compose) → dev → staging → prod
```

Rules:

1. **Config only** — no env-specific code forks (`APP_ENV`, backend toggles, catalog names).
2. **CI green** on the commit/tag before CD (`ci-ok` / `CI gate`).
3. **Migrations before** traffic cutover when schema changes (see migrations doc).
4. **Databricks jobs stay paused** until DDL + grants + smoke succeed.
5. **Prod** uses GitHub Environment protection (required reviewers) when CD is enabled.

## Application deploy (container)

### Images

Built in CI (no push by default):

- `infra/docker/Dockerfile.api` → `autoresolve-api:<tag>`
- `infra/docker/Dockerfile.frontend` → `autoresolve-frontend:<tag>`

### Local / VM-style (Compose)

```bash
docker compose -f infra/compose/docker-compose.yml --env-file infra/compose/.env.compose up --build -d
python infra/scripts/smoke-api.py
```

For a shared host, copy `.env` from the secrets checklist, set `PERSISTENCE_BACKEND=sql`, point `DATABASE_URL` at managed Postgres, and set `CORS_ORIGINS` / `JWT_SECRET_KEY` for that environment.

### CD (GitHub Actions)

Workflow: `.github/workflows/cd.yml` (`workflow_dispatch`).

| Gate | Behavior |
|---|---|
| `vars.ENABLE_CD` unset/`false` | No-op success (safe default) |
| `vars.ENABLE_CD=true` | Login → build/push images → optional deploy webhook |

Required when enabled (repository or Environment secrets):

| Secret | Purpose |
|---|---|
| `REGISTRY_URL` | e.g. `ghcr.io/org` |
| `REGISTRY_USERNAME` | Registry user |
| `REGISTRY_PASSWORD` | PAT / token |
| `DEPLOY_WEBHOOK_URL` | Optional HTTPS webhook your platform calls to roll pods/VMs |

Inputs: `environment` = `dev` \| `staging` \| `prod`; `image_tag` (default `latest`).

After CD: run smoke against the target base URL (`API_BASE_URL=… python infra/scripts/smoke-api.py`).

## Databricks deploy (ordered)

1. Follow [workspace-setup.md](../databricks/workspace-setup.md) for the target env catalog.
2. Apply UC schemas/volumes/grants → Bronze/Silver/Gold/AI SQL under `databricks/sql/`.
3. Import jobs from `databricks/jobs/` (**paused**).
4. Configure Vector Search / embeddings / Model Serving per existing runbooks.
5. Point API env at warehouse + catalog (`DATABRICKS_*`, `INCIDENT_BACKEND=warehouse` when ready).
6. Unpause medallion schedule only after quarantine/freshness checks look healthy ([pipeline-monitoring.md](pipeline-monitoring.md)).

## Pre-flight checklist

- [ ] CI green on release commit/tag  
- [ ] Secrets present for target env (see environment matrix)  
- [ ] Postgres reachable; Alembic `upgrade head` plan reviewed  
- [ ] Databricks SP grants applied; jobs still paused  
- [ ] `JWT_SECRET_KEY` rotated from Compose defaults  
- [ ] Smoke users documented (or SSO wired later)  
- [ ] Rollback owner + previous image tag recorded  

## Explicit non-claims

This repository phase does **not** assert that:

- Images were published to a real registry  
- GitHub Environments / reviewers are configured in your org  
- Unity Catalog DDL was executed in a live workspace  
- Production traffic was cut over  

Those are operator steps using these runbooks.

## Next

All implementation-plan phases **1–22** are complete for offline/scaffold delivery. Ongoing work is operational apply + hardening outside the phase tracker.
