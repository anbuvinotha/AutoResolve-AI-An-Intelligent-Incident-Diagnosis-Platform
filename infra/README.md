# Infrastructure

Docker, Compose, and helper scripts for AutoResolve AI.

**Implementation status:** Phases 19–22 COMPLETE — Docker/Compose, CI/CD, testing gates, deployment runbooks.

## Layout

```
docker/     Dockerfile.api, Dockerfile.frontend, nginx.frontend.conf
compose/    docker-compose.yml, .env.compose
scripts/    api-entrypoint.sh, validate-compose.py, smoke-api.py, deploy-checklist.py
```

## Quick start

```bash
docker compose -f infra/compose/docker-compose.yml --env-file infra/compose/.env.compose up --build
python infra/scripts/deploy-checklist.py
```

- UI: http://localhost:8080  
- API: http://localhost:8000  
- Deploy hub: [`docs/engineering/deployment-phase22.md`](../docs/engineering/deployment-phase22.md)
