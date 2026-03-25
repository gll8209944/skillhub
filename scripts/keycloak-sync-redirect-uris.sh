#!/usr/bin/env bash
# 在部署目录执行（与 docker-compose.yml、.env 同级）。
# 用 kcadm 把公网 http://<IP>/ 与 http://<IP>/* 合并进 skillhub-web / skillhub-api 的 redirectUris、webOrigins。
# 背景：Keycloak 首次 import 后，后续 deploy 不会覆盖已有客户端，易导致 Invalid redirect_uri。
set -euo pipefail
DEPLOY_DIR="${DEPLOY_DIR:-$(pwd)}"
cd "$DEPLOY_DIR"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source ./.env
  set +a
fi

PUBLIC_IP="${1:-${PUBLIC_IP:-}}"
if [[ -z "$PUBLIC_IP" ]]; then
  echo "用法: $0 <公网IP>  或在 .env 中设置 PUBLIC_IP" >&2
  exit 1
fi

CONTAINER="${KEYCLOAK_CONTAINER:-sh-keycloak}"
KC_USER="${KC_ADMIN:-admin}"
KC_PASS="${KC_PASSWORD:-admin2026}"
ORIGIN="http://${PUBLIC_IP}"
NEED_RU1="${ORIGIN}/*"
NEED_RU2="${ORIGIN}/"

docker exec "$CONTAINER" /opt/keycloak/bin/kcadm.sh config credentials \
  --server http://127.0.0.1:8080/auth --realm master \
  --user "$KC_USER" --password "$KC_PASS" >/dev/null

resolve_internal_id() {
  local client_id="$1"
  local raw
  raw=$(docker exec "$CONTAINER" /opt/keycloak/bin/kcadm.sh get clients -r skillhub -q "clientId=${client_id}" 2>/dev/null) || true
  if command -v python3 >/dev/null 2>&1; then
    printf '%s' "$raw" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[0]['id'] if d else '')" 2>/dev/null || true
  else
    printf '%s' "$raw" | grep -oE '"id"\s*:\s*"[a-f0-9-]{10,}"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/' || true
  fi
}

patch_client_json() {
  python3 - "$1" "$ORIGIN" "$NEED_RU1" "$NEED_RU2" <<'PY'
import json, sys
path, origin, ru1, ru2 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
with open(path) as f:
    c = json.load(f)
ru = list(c.get("redirectUris") or [])
wo = list(c.get("webOrigins") or [])
for x in (ru1, ru2):
    if x not in ru:
        ru.append(x)
if origin not in wo and "*" not in wo:
    wo.append(origin)
c["redirectUris"] = ru
c["webOrigins"] = wo
with open(path, "w") as f:
    json.dump(c, f)
PY
}

for CLIENT_ID in skillhub-web skillhub-api; do
  IID="$(resolve_internal_id "$CLIENT_ID")"
  if [[ -z "$IID" ]]; then
    echo "跳过: realm skillhub 中未找到 clientId=$CLIENT_ID" >&2
    continue
  fi
  echo "更新 Keycloak 客户端 $CLIENT_ID (id=$IID) ..."
  TMP_IN="$(mktemp)"
  TMP_OUT="$(mktemp)"
  docker exec "$CONTAINER" /opt/keycloak/bin/kcadm.sh get "clients/${IID}" -r skillhub >"$TMP_IN"
  cp "$TMP_IN" "$TMP_OUT"
  patch_client_json "$TMP_OUT"
  docker cp "$TMP_OUT" "${CONTAINER}:/tmp/kc-redirect-patch.json"
  docker exec "$CONTAINER" /opt/keycloak/bin/kcadm.sh update "clients/${IID}" -r skillhub -f /tmp/kc-redirect-patch.json
  docker exec "$CONTAINER" rm -f /tmp/kc-redirect-patch.json
  rm -f "$TMP_IN" "$TMP_OUT"
done

echo "完成。已确保 redirect_uri 含: ${NEED_RU1} 与 ${NEED_RU2}"
