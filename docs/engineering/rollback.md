# Rollback

**Phase:** 22

## Principles

1. Prefer **roll forward** (hotfix image + migration) over destructive downgrades in staging/prod.
2. Record the previous known-good **image tag** before every CD run.
3. Pause Databricks jobs that amplify bad data before fixing pipelines.

## Application (containers)

1. Identify last good tag (GHCR/ACR digest or Compose image tag).  
2. Redeploy previous `autoresolve-api` and `autoresolve-frontend` tags via your platform or CD webhook.  
3. Confirm:

```bash
API_BASE_URL=https://api.example python infra/scripts/smoke-api.py
curl -fsS "$API_BASE_URL/health/ready"
```

4. If the bad release included a **breaking migration**, do **not** only roll the image — restore DB from pre-migrate snapshot or apply a forward-fix revision.

### Compose example

```bash
# Pin tags in compose override or retag local images, then:
docker compose -f infra/compose/docker-compose.yml up -d api frontend
```

## Database

| Situation | Action |
|---|---|
| App-only bug | Image rollback; leave schema at head |
| Migration applied, app incompatible | Snapshot restore **or** forward migration; avoid `downgrade` on prod |
| Dev/local reset | `alembic downgrade <rev>` then `upgrade head`, or recreate volume (`docker compose down -v`) |

Dev-only downgrade chain (destructive):

```bash
cd backend
alembic downgrade 002_auth_tables   # example
alembic upgrade head
```

## Databricks

1. **Pause** medallion / embedding / vector sync jobs.  
2. Revert notebook/job definition to prior committed revision if a bad transform shipped.  
3. Quarantine surge: leave bad files in quarantine; do not auto-delete Gold without review.  
4. Vector/Serving: point API back to previous endpoint/version if Model Serving was swapped ([mlflow-phase18.md](mlflow-phase18.md)).  
5. Resume jobs only after freshness SQL probes pass ([pipeline-monitoring.md](pipeline-monitoring.md)).

## CD / GitHub Actions

- `concurrency.group: cd-<env>` prevents overlapping deploys; do not cancel an in-flight prod deploy unless the platform supports safe abort.  
- If `ENABLE_CD=true` push succeeded but webhook failed: images exist in registry — redeploy previous tag via webhook manually.  
- Disable CD: set `ENABLE_CD=false` (repository variable).

## Communication

Page platform on-call for prod rollback; note incident id, bad tag, good tag, and whether DB restore was required.
