#!/bin/sh
# API container entrypoint — wait for Postgres, migrate, then exec CMD.
set -eu

RUN_MIGRATIONS="${RUN_MIGRATIONS:-true}"
DB_WAIT_SECONDS="${DB_WAIT_SECONDS:-60}"

wait_for_db() {
  if [ -z "${DATABASE_URL:-}" ]; then
    echo "DATABASE_URL not set; skipping DB wait"
    return 0
  fi
  echo "Waiting up to ${DB_WAIT_SECONDS}s for database..."
  python - <<'PY'
import os, sys, time
from urllib.parse import urlparse

raw = os.environ.get("DATABASE_URL", "")
url = raw.replace("postgresql+psycopg://", "postgresql://", 1)
parsed = urlparse(url)
host = parsed.hostname or "localhost"
port = parsed.port or 5432
deadline = time.time() + int(os.environ.get("DB_WAIT_SECONDS", "60"))
last = None
while time.time() < deadline:
    try:
        import socket
        with socket.create_connection((host, port), timeout=2):
            print(f"database reachable at {host}:{port}")
            sys.exit(0)
    except OSError as exc:
        last = exc
        time.sleep(1)
print(f"database not reachable: {last}", file=sys.stderr)
sys.exit(1)
PY
}

wait_for_db

if [ "$RUN_MIGRATIONS" = "true" ]; then
  echo "Running alembic upgrade head..."
  alembic upgrade head
fi

exec "$@"
