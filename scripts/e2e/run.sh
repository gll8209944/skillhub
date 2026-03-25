#!/usr/bin/env bash
# SH-24: bring up Compose (optional), migrate, API, then CLI E2E pytest.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

wait_tcp() {
  local host="$1" port="$2" label="$3" max="${4:-90}"
  local i
  for i in $(seq 1 "$max"); do
    if bash -c "echo >/dev/tcp/${host}/${port}" 2>/dev/null; then
      echo "ok: ${label} ${host}:${port}"
      return 0
    fi
    sleep 2
  done
  echo "timeout waiting for ${label} ${host}:${port}" >&2
  return 1
}

wait_http() {
  local url="$1" label="$2" max="${3:-90}"
  local i
  for i in $(seq 1 "$max"); do
    if curl -sf "$url" >/dev/null; then
      echo "ok: ${label}"
      return 0
    fi
    sleep 2
  done
  echo "timeout waiting for ${label} (${url})" >&2
  return 1
}

if [[ "${SKILLHUB_E2E_UP_COMPOSE:-1}" == "1" ]]; then
  docker compose -f infra/docker-compose.yml up -d
fi

wait_tcp 127.0.0.1 25432 "postgres"
wait_tcp 127.0.0.1 26379 "redis"
wait_tcp 127.0.0.1 29000 "minio"
wait_keycloak_container() {
  local i status
  for i in $(seq 1 180); do
    status="$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' skillhub-keycloak 2>/dev/null || echo missing)"
    if [[ "$status" == "healthy" ]]; then
      echo "ok: keycloak container healthy"
      return 0
    fi
    sleep 2
  done
  echo "timeout: keycloak container status=${status:-unknown}" >&2
  docker logs skillhub-keycloak --tail 80 >&2 || true
  return 1
}
wait_keycloak_container

uv sync --all-extras
uv run alembic upgrade head

API_PID=""
cleanup() {
  if [[ -n "${API_PID}" ]] && kill -0 "${API_PID}" 2>/dev/null; then
    kill "${API_PID}" 2>/dev/null || true
    wait "${API_PID}" 2>/dev/null || true
  fi
}
trap cleanup EXIT

export SKILLHUB_DATABASE_URL="${SKILLHUB_DATABASE_URL:-postgresql+asyncpg://skillhub:skillhub@127.0.0.1:25432/skillhub}"
export SKILLHUB_REDIS_URL="${SKILLHUB_REDIS_URL:-redis://127.0.0.1:26379/0}"
export SKILLHUB_MINIO_ENDPOINT="${SKILLHUB_MINIO_ENDPOINT:-127.0.0.1:29000}"
export SKILLHUB_KEYCLOAK_URL="${SKILLHUB_KEYCLOAK_URL:-http://127.0.0.1:28080}"
export SKILLHUB_E2E_API_URL="${SKILLHUB_E2E_API_URL:-http://127.0.0.1:8899}"
export SKILLHUB_E2E_KEYCLOAK_URL="${SKILLHUB_E2E_KEYCLOAK_URL:-http://127.0.0.1:28080}"

api_healthy() {
  curl -sf "${SKILLHUB_E2E_API_URL}/api/v1/health" | python -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get('status')=='healthy' else 1)"
}

if api_healthy 2>/dev/null; then
  echo "API already healthy on ${SKILLHUB_E2E_API_URL}"
else
  echo "starting uvicorn on 8899..."
  nohup uv run uvicorn skillhub.main:app --host 0.0.0.0 --port 8899 > /tmp/skillhub-cli-e2e-api.log 2>&1 &
  API_PID=$!
fi

deadline=$((SECONDS + 240))
while (( SECONDS < deadline )); do
  if api_healthy 2>/dev/null; then
    echo "API healthy"
    break
  fi
  sleep 2
done
if ! api_healthy 2>/dev/null; then
  echo "API failed to become healthy. Log:" >&2
  cat /tmp/skillhub-cli-e2e-api.log >&2 || true
  exit 1
fi

export SKILLHUB_CLI_E2E=1
uv run pytest tests/e2e/test_cli_real_stack.py -vv --tb=short --no-cov
