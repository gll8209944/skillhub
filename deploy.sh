#!/usr/bin/env bash
###############################################################################
# SkillHub 一键部署脚本
#
# 用法:
#   本地执行: ./deploy.sh <SERVER_IP> <SSH_USER>
#   示例:     ./deploy.sh 8.136.122.123 guolinlin
#
# Docker Hub 拉取失败（EOF / timeout）时，使用 DaoCloud 镜像加速基础镜像：
#   USE_CN_MIRROR=1 ./deploy.sh <SERVER_IP> <SSH_USER>
# 或自行指定：
#   PY_BASE_IMAGE=docker.m.daocloud.io/library/python:3.11-slim \
#   NODE_BASE_IMAGE=docker.m.daocloud.io/library/node:18-alpine \
#   NGINX_BASE_IMAGE=docker.m.daocloud.io/library/nginx:alpine \
#   ./deploy.sh <SERVER_IP> <SSH_USER>
#
# 流程:
#   1. 本地构建 Docker 镜像
#   2. 导出镜像为 tar 文件
#   3. scp 传输到服务器
#   4. 服务器加载镜像 + 传输配置 + 启动服务
###############################################################################

set -euo pipefail

SERVER_IP="${1:?用法: ./deploy.sh <SERVER_IP> <SSH_USER>}"
SSH_USER="${2:?用法: ./deploy.sh <SERVER_IP> <SSH_USER>}"
SSH_TARGET="${SSH_USER}@${SERVER_IP}"
DEPLOY_DIR="/home/${SSH_USER}/skillhub"

# 云端多为 linux/amd64；本机 Apple Silicon 默认构建 arm64 会导致 ECS 无法运行镜像
DOCKER_PLATFORM="${DOCKER_PLATFORM:-linux/amd64}"

# 基础镜像（可被 USE_CN_MIRROR=1 或下方 *_BASE_IMAGE 覆盖）
PY_BASE_IMAGE="${PY_BASE_IMAGE:-python:3.11-slim}"
NODE_BASE_IMAGE="${NODE_BASE_IMAGE:-node:18-alpine}"
NGINX_BASE_IMAGE="${NGINX_BASE_IMAGE:-nginx:alpine}"
if [[ "${USE_CN_MIRROR:-0}" == "1" ]]; then
  # 仍为短名默认时才替换为 DaoCloud，避免覆盖用户自定义 *_BASE_IMAGE
  [[ "$PY_BASE_IMAGE" == python:3.11-slim ]] && PY_BASE_IMAGE="docker.m.daocloud.io/library/python:3.11-slim"
  [[ "$NODE_BASE_IMAGE" == node:18-alpine ]] && NODE_BASE_IMAGE="docker.m.daocloud.io/library/node:18-alpine"
  [[ "$NGINX_BASE_IMAGE" == nginx:alpine ]] && NGINX_BASE_IMAGE="docker.m.daocloud.io/library/nginx:alpine"
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================"
echo "  SkillHub 部署 -> ${SERVER_IP}"
echo "  平台: ${DOCKER_PLATFORM}（仅更新 API/Web 镜像；不会从本地上传技能包）"
echo "  基础镜像: PY=${PY_BASE_IMAGE} NODE=${NODE_BASE_IMAGE} NGINX=${NGINX_BASE_IMAGE}"
echo "============================================"

# ── Step 1: 本地构建镜像 ──────────────────────────────────────────────
echo ""
echo "[1/6] 构建后端镜像..."
docker build --platform "${DOCKER_PLATFORM}" -t skillhub-api:latest \
  --build-arg PY_BASE="${PY_BASE_IMAGE}" \
  -f Dockerfile .

echo ""
echo "[2/6] 构建前端镜像..."
docker build --platform "${DOCKER_PLATFORM}" -t skillhub-web:latest \
  --build-arg NODE_BASE="${NODE_BASE_IMAGE}" \
  --build-arg NGINX_BASE="${NGINX_BASE_IMAGE}" \
  --build-arg VITE_KEYCLOAK_URL="http://${SERVER_IP}/auth" \
  --build-arg VITE_API_BASE_URL="http://${SERVER_IP}" \
  -f web/Dockerfile ./web

# ── Step 2: 导出镜像 ─────────────────────────────────────────────────
echo ""
echo "[3/6] 导出镜像为 tar..."
mkdir -p /tmp/skillhub-deploy
docker save skillhub-api:latest | gzip > /tmp/skillhub-deploy/skillhub-api.tar.gz
docker save skillhub-web:latest | gzip > /tmp/skillhub-deploy/skillhub-web.tar.gz

echo "  镜像大小:"
ls -lh /tmp/skillhub-deploy/*.tar.gz

# ── Step 3: 传输到服务器 ──────────────────────────────────────────────
echo ""
echo "[4/6] 传输文件到服务器..."
ssh "$SSH_TARGET" "mkdir -p ${DEPLOY_DIR}/infra/config/keycloak"

# Keycloak 不接受 http://*:80/* 这类通配主机名；公网 SPA 的 redirect_uri 为 http://<PUBLIC_IP>/
# 部署时必须把该来源写入 skillhub-web / skillhub-api 的 Valid redirect URIs（首次 import-realm 时生效）。
RENDERED_REALM="/tmp/skillhub-realm.deploy.${SERVER_IP}.json"
ORIGIN="http://${SERVER_IP}"
if command -v jq &>/dev/null; then
  jq --arg o "$ORIGIN" '
    .clients |= map(
      if .clientId == "skillhub-web" then
        .redirectUris = ((.redirectUris // []) + [($o + "/*"), ($o + "/")] | unique)
        | .webOrigins = ((.webOrigins // []) + [$o] | unique)
      elif .clientId == "skillhub-api" then
        .redirectUris = ((.redirectUris // []) + [($o + "/*"), ($o + "/")] | unique)
        | .webOrigins = ((.webOrigins // []) + [$o] | unique)
      else . end
    )
  ' "${SCRIPT_DIR}/infra/config/keycloak/skillhub-realm.json" > "$RENDERED_REALM"
  echo "  已用 jq 注入公网 redirect URIs: ${ORIGIN}/* 、${ORIGIN}/"
else
  echo "  警告: 本机未安装 jq，跳过公网 redirect URI 注入。云端登录会因 Invalid redirect_uri 失败。"
  echo "  请安装 jq（brew install jq / apt install jq）后重新执行 deploy，或在 Keycloak 控制台手动添加。"
  cp "${SCRIPT_DIR}/infra/config/keycloak/skillhub-realm.json" "$RENDERED_REALM"
fi

scp /tmp/skillhub-deploy/skillhub-api.tar.gz "$SSH_TARGET:${DEPLOY_DIR}/"
scp /tmp/skillhub-deploy/skillhub-web.tar.gz "$SSH_TARGET:${DEPLOY_DIR}/"
scp docker-compose.prod.yml "$SSH_TARGET:${DEPLOY_DIR}/docker-compose.yml"
scp "$RENDERED_REALM" "$SSH_TARGET:${DEPLOY_DIR}/infra/config/keycloak/skillhub-realm.json"

ssh "$SSH_TARGET" "mkdir -p ${DEPLOY_DIR}/scripts"
scp "${SCRIPT_DIR}/scripts/keycloak-allow-http.sh" "$SSH_TARGET:${DEPLOY_DIR}/scripts/"
scp "${SCRIPT_DIR}/scripts/keycloak-sync-redirect-uris.sh" "$SSH_TARGET:${DEPLOY_DIR}/scripts/"
ssh "$SSH_TARGET" "chmod +x ${DEPLOY_DIR}/scripts/keycloak-allow-http.sh ${DEPLOY_DIR}/scripts/keycloak-sync-redirect-uris.sh"

# 仅在远端尚无 .env 时写入模板，避免覆盖已有 MinIO/PG 密码（与「不破坏云端数据」一致）
if ssh "$SSH_TARGET" "test -f ${DEPLOY_DIR}/.env"; then
  echo "  保留远端已有 ${DEPLOY_DIR}/.env（未覆盖）"
else
  echo "  远端无 .env，写入默认模板（请按需修改密码与 MinIO 账号）"
  ssh "$SSH_TARGET" "cat > ${DEPLOY_DIR}/.env << 'ENVEOF'
PUBLIC_IP=${SERVER_IP}
PG_PASSWORD=skillhub2026
REDIS_PASSWORD=redis2026
MINIO_USER=minioadmin
MINIO_PASSWORD=minio2026
KC_ADMIN=admin
KC_PASSWORD=admin2026
ENVEOF"
fi

# ── Step 4: 服务器端安装 Docker（如未安装）─────────────────────────────
echo ""
echo "[5/6] 服务器环境检查与 Docker 安装..."
ssh "$SSH_TARGET" 'bash -s' << 'REMOTE_SETUP'
set -euo pipefail

if ! command -v docker &>/dev/null; then
  echo "安装 Docker..."
  curl -fsSL https://get.docker.com | sh
  sudo systemctl enable docker
  sudo systemctl start docker
  sudo usermod -aG docker "$USER"
  echo "Docker 安装完成，需要重新登录以应用 docker 组权限"
fi

docker --version
docker compose version 2>/dev/null || {
  echo "安装 Docker Compose 插件..."
  sudo apt-get update -qq && sudo apt-get install -y -qq docker-compose-plugin
}
REMOTE_SETUP

# ── Step 5: 加载镜像并启动 ────────────────────────────────────────────
echo ""
echo "[6/6] 加载镜像并启动服务..."
ssh "$SSH_TARGET" "bash -s" << REMOTE_START
set -euo pipefail
cd ${DEPLOY_DIR}

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source ./.env
  set +a
fi

echo "加载 API 镜像..."
docker load < skillhub-api.tar.gz

echo "加载 Web 镜像..."
docker load < skillhub-web.tar.gz

echo "清理 tar 文件..."
rm -f skillhub-api.tar.gz skillhub-web.tar.gz

echo "停止旧服务（如有）..."
docker compose down 2>/dev/null || true

echo "启动所有服务..."
docker compose up -d

echo ""
echo "等待服务就绪 (60s)..."
sleep 60

echo ""
echo "服务状态:"
docker compose ps

echo ""
echo "配置 Keycloak：master / skillhub 允许纯 HTTP（sslRequired=NONE），避免公网用 http://IP 打开控制台时出现「HTTPS required」..."
KC_USER="\${KC_ADMIN:-admin}"
KC_PASS="\${KC_PASSWORD:-admin2026}"
CRED_OK=0
for i in {1..12}; do
  if docker exec sh-keycloak /opt/keycloak/bin/kcadm.sh config credentials --server http://127.0.0.1:8080/auth --realm master --user "\$KC_USER" --password "\$KC_PASS" 2>/dev/null; then
    CRED_OK=1
    break
  fi
  echo "  等待 Keycloak Admin API... (\$i/12)"
  sleep 10
done
if [[ "\$CRED_OK" -eq 1 ]]; then
  docker exec sh-keycloak /opt/keycloak/bin/kcadm.sh update realms/master -s sslRequired=NONE 2>/dev/null || true
  docker exec sh-keycloak /opt/keycloak/bin/kcadm.sh update realms/skillhub -s sslRequired=NONE 2>/dev/null || true
  echo "  已更新: master + skillhub -> sslRequired=NONE（仅适用于演示/内网 HTTP；生产请使用 HTTPS）"
  if [[ -x ${DEPLOY_DIR}/scripts/keycloak-sync-redirect-uris.sh ]]; then
    if bash ${DEPLOY_DIR}/scripts/keycloak-sync-redirect-uris.sh "${SERVER_IP}"; then
      echo "  已同步 skillhub-web / skillhub-api 的公网 redirect_uri（避免 Invalid redirect_uri）"
    else
      echo "  警告: redirect_uri 自动同步失败，请在服务器执行: ${DEPLOY_DIR}/scripts/keycloak-sync-redirect-uris.sh ${SERVER_IP}"
    fi
  fi
else
  echo "  警告: 容器内 kcadm 无法登录 admin；请检查 KC_ADMIN/KC_PASSWORD 或稍后手动将 master realm 的 SSL 要求改为 none"
fi

echo ""
if [[ "${SKIP_ALEMBIC:-0}" == "1" ]]; then
  echo "已设置 SKIP_ALEMBIC=1，跳过 Alembic 迁移（仅当确定库结构已对齐时使用）"
else
  echo "运行数据库结构迁移（Alembic，不删除技能包元数据；对象仍在 MinIO）..."
  docker compose run --rm migrate 2>/dev/null || echo "迁移服务可能已自动完成"
fi

echo ""
echo "============================================"
echo "  部署完成！"
echo "============================================"
echo ""
echo "  Web:      http://${SERVER_IP}"
echo "  API:      http://${SERVER_IP}/api/v1/health"
echo "  Keycloak: http://${SERVER_IP}/auth"
echo ""
echo "  Keycloak 管理员: admin / admin2026"
echo "  测试用户:        admin / admin123"
echo "  测试用户:        developer / dev123"
echo ""
REMOTE_START

# 清理本地临时文件
rm -rf /tmp/skillhub-deploy
rm -f "$RENDERED_REALM"

echo ""
echo "本地临时文件已清理。部署完成！"
echo ""
echo "访问地址:"
echo "  Web:      http://${SERVER_IP}"
echo "  API Doc:  http://${SERVER_IP}/api/v1/health"
echo "  Keycloak: http://${SERVER_IP}/auth"
echo ""
echo "【OIDC】若仍提示 Invalid redirect_uri，在服务器执行:"
echo "    ${DEPLOY_DIR}/scripts/keycloak-sync-redirect-uris.sh ${SERVER_IP}"
echo "  或控制台为 skillhub-web / skillhub-api 增加: http://${SERVER_IP}/* 与 http://${SERVER_IP}/"
echo ""
echo "【HTTPS required】本次部署已在服务端尝试将 master/skillhub 设为 sslRequired=NONE。"
echo "  亦可 SSH 至服务器后在 ${DEPLOY_DIR} 执行: ./scripts/keycloak-allow-http.sh"
