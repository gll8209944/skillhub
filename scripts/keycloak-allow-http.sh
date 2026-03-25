#!/usr/bin/env bash
# 在 SkillHub 部署目录执行（与 docker-compose.yml、.env 同级），用于已上线环境一次性修复：
# Keycloak 管理控制台 / master 授权页在「仅用 http://公网IP」访问时出现「HTTPS required」。
#
# 做法：容器内 kcadm 将 master 与 skillhub 的 sslRequired 设为 NONE。
# 警告：公网 HTTP 无 TLS，仅适合演示；生产请配置 HTTPS 与正式证书。
set -euo pipefail
DEPLOY_DIR="${DEPLOY_DIR:-$(pwd)}"
cd "$DEPLOY_DIR"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source ./.env
  set +a
fi

KC_USER="${KC_ADMIN:-admin}"
KC_PASS="${KC_PASSWORD:-admin2026}"
CONTAINER="${KEYCLOAK_CONTAINER:-sh-keycloak}"

echo "Keycloak 容器: $CONTAINER；将 master / skillhub 设为 sslRequired=NONE ..."

CRED_OK=0
for i in {1..12}; do
  if docker exec "$CONTAINER" /opt/keycloak/bin/kcadm.sh config credentials \
    --server http://127.0.0.1:8080/auth --realm master \
    --user "$KC_USER" --password "$KC_PASS" 2>/dev/null; then
    CRED_OK=1
    break
  fi
  echo "  等待 Keycloak Admin API... ($i/12)"
  sleep 10
done

if [[ "$CRED_OK" -ne 1 ]]; then
  echo "错误: kcadm 无法登录。请检查容器名、KC_ADMIN/KC_PASSWORD，以及 Keycloak 是否已启动。" >&2
  exit 1
fi

docker exec "$CONTAINER" /opt/keycloak/bin/kcadm.sh update realms/master -s sslRequired=NONE
docker exec "$CONTAINER" /opt/keycloak/bin/kcadm.sh update realms/skillhub -s sslRequired=NONE 2>/dev/null || \
  echo "提示: skillhub realm 不存在则跳过（首次导入前属正常）"

echo "完成。请用浏览器刷新 http://<你的公网IP>/auth/admin/master/console/"
