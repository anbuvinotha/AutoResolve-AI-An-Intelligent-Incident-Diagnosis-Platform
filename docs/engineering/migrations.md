# PostgreSQL Migration Procedure

**Phase:** 22  
**Tooling:** Alembic under `backend/alembic/`

## Revisions (v1)

| Revision | Purpose |
|---|---|
| `001_diagnosis_requests` | Diagnosis request/result persistence |
| `002_auth_tables` | Users, refresh tokens, audit |
| `003_feedback` | Engineer feedback SoR |

## Local / Compose

API entrypoint runs `alembic upgrade head` when `RUN_MIGRATIONS=true` (default in Compose).

Disable only when an external job owns migrations:

```bash
RUN_MIGRATIONS=false
```

## Shared / staging / prod

From a machine with network access to Postgres and the release checkout:

```bash
cd backend
export DATABASE_URL='postgresql+psycopg://USER:PASS@HOST:5432/DB'
pip install -e .
alembic current
alembic history
alembic upgrade head
alembic current   # confirm head
```

Then:

```bash
python ../infra/scripts/smoke-api.py   # with API_BASE_URL pointing at the env
```

Seed admin/engineer/viewer users are created on API startup via repository `seed_defaults` when using SQL (see `docs/engineering/auth-phase15.md`). Change passwords immediately in shared envs.

## Policy

1. **Forward-only in prod** — prefer a new revision that expands/contracts safely over `downgrade` on live data.
2. Migrations must be **backward compatible** for one release when possible (expand → deploy app → contract).
3. Never commit secrets; `DATABASE_URL` comes from the environment / secret manager.
4. Take a DB snapshot/backup before prod `upgrade` when the change is non-trivial.

## Failure handling

| Symptom | Action |
|---|---|
| `upgrade` fails mid-way | Do not start new API replicas; restore from backup or fix forward with a hotfix revision |
| App starts against old schema | Ensure entrypoint migrations ran or run `upgrade head` before traffic |
| Drift vs models | Prefer Alembic revisions; avoid relying on `create_all` outside local/test |

Downgrade is documented only for **dev recovery** in [rollback.md](rollback.md).
