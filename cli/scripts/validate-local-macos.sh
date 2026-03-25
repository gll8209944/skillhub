#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLI_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

REGISTRY_URL="${SKILLHUB_REGISTRY_URL:-http://localhost:8100}"
KEYCLOAK_URL="${SKILLHUB_KEYCLOAK_URL:-http://localhost:28080}"
SEARCH_QUERY="${SKILLHUB_SEARCH_QUERY:-api}"
INFO_SKILL="${SKILLHUB_INFO_SKILL:-api-design-principles}"
INSTALL_SKILL="${SKILLHUB_INSTALL_SKILL:-api-design-principles}"
WITH_AUTH=0

if [[ "${1:-}" == "--with-auth" ]]; then
  WITH_AUTH=1
fi

echo "==> SkillHub CLI macOS local validation"
echo "    registry : ${REGISTRY_URL}"
echo "    keycloak : ${KEYCLOAK_URL}"
echo "    cli dir  : ${CLI_DIR}"

command -v uv >/dev/null
command -v curl >/dev/null
command -v python3 >/dev/null

tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/skillhub-cli-validate.XXXXXX")"
cleanup() {
  rm -rf "${tmp_dir}"
}
trap cleanup EXIT

echo
echo "==> Backend health"
curl -fsS "${REGISTRY_URL}/api/v1/health" >/dev/null

echo
echo "==> Sync CLI dependencies"
cd "${CLI_DIR}"
uv sync --python 3.11 >/dev/null

echo
echo "==> Smoke tests"
SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
uv run --python 3.11 skillhub --version

SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
uv run --python 3.11 skillhub health

echo
echo "==> Real API checks"
SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
uv run --python 3.11 skillhub search "${SEARCH_QUERY}" --page 1

SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
uv run --python 3.11 skillhub info "${INFO_SKILL}"

echo
echo "==> Install smoke in isolated temp dir"
mkdir -p "${tmp_dir}/.cursor"
cd "${tmp_dir}"
SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
uv run --project "${CLI_DIR}" --python 3.11 skillhub install "${INSTALL_SKILL}" --agent cursor -y

SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
uv run --project "${CLI_DIR}" --python 3.11 skillhub list

if [[ "${WITH_AUTH}" -eq 1 ]]; then
  echo
  echo "==> Optional auth flow"
  echo "    test users: admin/admin123 or developer/dev123"
  SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
  SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
  uv run --project "${CLI_DIR}" --python 3.11 skillhub login

  SKILLHUB_REGISTRY_URL="${REGISTRY_URL}" \
  SKILLHUB_KEYCLOAK_URL="${KEYCLOAK_URL}" \
  uv run --project "${CLI_DIR}" --python 3.11 skillhub whoami
fi

echo
echo "CLI local validation passed."
