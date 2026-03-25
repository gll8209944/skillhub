#!/usr/bin/env bash
###############################################################################
# SkillHub 源码部署脚本（开发调试阶段推荐）
#
# 用法:
#   全量部署:     ./deploy-src.sh <SERVER_IP> <SSH_USER>
#   仅后端:       ./deploy-src.sh <SERVER_IP> <SSH_USER> --backend-only
#   仅前端:       ./deploy-src.sh <SERVER_IP> <SSH_USER> --frontend-only
#   首次初始化:   ./deploy-src.sh <SERVER_IP> <SSH_USER> --init
#
# 与 deploy.sh（镜像部署）的区别:
#   - 无需 docker build / save / load，直接 rsync 源码
#   - 更新耗时 ~30 秒 vs 镜像部署 ~5-10 分钟
#   - 适用于开发调试阶段的快速迭代
###############################################################################

set -euo pipefail

SERVER_IP="${1:?用法: ./deploy-src.sh <SERVER_IP> <SSH_USER> [--backend-only|--frontend-only|--init]}"
SSH_USER="${2:?用法: ./deploy-src.sh <SERVER_IP> <SSH_USER> [--backend-only|--frontend-only|--init]}"
MODE="${3:---full}"
SSH_TARGET="${SSH_USER}@${SERVER_IP}"
DEPLOY_DIR="/home/${SSH_USER}/skillhub-src"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

RSYNC_EXCLUDES=(
  --exclude='__pycache__'
  --exclude='.venv'
  --exclude='web/node_modules'
  --exclude='web/dist'
  --exclude='.git'
  --exclude='*.tar.gz'
  --exclude='.coverage'
  --exclude='.mypy_cache'
  --exclude='.pytest_cache'
  --exclude='.ruff_cache'
  --exclude='tsconfig.tsbuildinfo'
)

echo "============================================"
echo "  SkillHub 源码部署 -> ${SERVER_IP}"
echo "  模式: ${MODE}"
echo "============================================"

# ── 首次初始化 ──────────────────────────────────────────────────────────
if [[ "$MODE" == "--init" ]]; then
  echo ""
  echo "[1/7] 检查服务器环境..."
  ssh "$SSH_TARGET" 'bash -s' << 'REMOTE_CHECK'
set -euo pipefail
echo "  Python: $(python3.11 --version 2>/dev/null || echo '未安装')"
echo "  Node:   $(node --version 2>/dev/null || echo '未安装')"
echo "  Nginx:  $(nginx -v 2>&1 || echo '未安装')"
echo "  Docker: $(docker --version 2>/dev/null || echo '未安装')"

MISSING=""
command -v python3.11 &>/dev/null || MISSING="${MISSING} python3.11"
command -v node &>/dev/null       || MISSING="${MISSING} nodejs"
command -v nginx &>/dev/null      || MISSING="${MISSING} nginx"

if [[ -n "$MISSING" ]]; then
  echo ""
  echo "  缺少依赖:${MISSING}"
  echo "  自动安装中..."
  sudo apt update -qq

  if ! command -v python3.11 &>/dev/null; then
    sudo apt install -y -qq python3.11 python3.11-venv python3.11-dev
  fi
  if ! command -v node &>/dev/null; then
    curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
    sudo apt install -y -qq nodejs
  fi
  if ! command -v nginx &>/dev/null; then
    sudo apt install -y -qq nginx
  fi
  echo "  依赖安装完成"
fi
REMOTE_CHECK

  echo ""
  echo "[2/7] 同步源码..."
  ssh "$SSH_TARGET" "mkdir -p ${DEPLOY_DIR}"
  rsync -avz --delete "${RSYNC_EXCLUDES[@]}" \
    ./ "${SSH_TARGET}:${DEPLOY_DIR}/"

  echo ""
  echo "[3/7] 创建 Python 虚拟环境并安装依赖..."
  ssh "$SSH_TARGET" "bash -s" << REMOTE_VENV
set -euo pipefail
cd ${DEPLOY_DIR}
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip -q
pip install -e . -q
echo "  Python 依赖安装完成"
REMOTE_VENV

  echo ""
  echo "[4/7] 写入环境变量..."
  # API 专用 .env — 只含 SKILLHUB_ 前缀（Pydantic Settings 会拒绝非前缀变量）
  if ssh "$SSH_TARGET" "test -f ${DEPLOY_DIR}/.env"; then
    echo "  保留远端已有 .env（未覆盖）"
  else
    ssh "$SSH_TARGET" "cat > ${DEPLOY_DIR}/.env << 'ENVEOF'
SKILLHUB_DATABASE_URL=postgresql+asyncpg://skillhub:skillhub2026@127.0.0.1:5432/skillhub
SKILLHUB_REDIS_URL=redis://:redis2026@127.0.0.1:6379/0
SKILLHUB_MINIO_ENDPOINT=127.0.0.1:9000
SKILLHUB_MINIO_ACCESS_KEY=hikrobot
SKILLHUB_MINIO_SECRET_KEY=Hik12345++
SKILLHUB_MINIO_SECURE=false
SKILLHUB_MINIO_PUBLIC_ENDPOINT=http://${SERVER_IP}:9000
SKILLHUB_KEYCLOAK_URL=http://127.0.0.1:8080/auth
SKILLHUB_KEYCLOAK_REALM=skillhub
SKILLHUB_KEYCLOAK_CLIENT_ID=skillhub-api
SKILLHUB_CORS_ORIGINS=http://${SERVER_IP}
ENVEOF"
    echo "  已写入 .env（API 专用）"
  fi

  # Docker Compose 中间件专用 .env.docker
  if ssh "$SSH_TARGET" "test -f ${DEPLOY_DIR}/.env.docker"; then
    echo "  保留远端已有 .env.docker（未覆盖）"
  else
    ssh "$SSH_TARGET" "cat > ${DEPLOY_DIR}/.env.docker << 'ENVEOF'
PUBLIC_IP=${SERVER_IP}
PG_PASSWORD=skillhub2026
REDIS_PASSWORD=redis2026
KC_ADMIN=admin
KC_PASSWORD=admin2026
ENVEOF"
    echo "  已写入 .env.docker（中间件专用）"
  fi

  echo ""
  echo "[5/7] 构建前端..."
  ssh "$SSH_TARGET" "bash -s" << REMOTE_WEB
set -euo pipefail
cd ${DEPLOY_DIR}/web
npm install --prefer-offline -q 2>/dev/null || npm install -q
VITE_KEYCLOAK_URL=http://${SERVER_IP}/auth \
VITE_API_BASE_URL=http://${SERVER_IP} \
npm run build
echo "  前端构建完成"
REMOTE_WEB

  echo ""
  echo "[6/7] 配置 Nginx 和 Systemd..."
  ssh "$SSH_TARGET" "bash -s" << REMOTE_SERVICES
set -euo pipefail

# Nginx 站点配置
sudo tee /etc/nginx/sites-available/skillhub > /dev/null << 'NGINX'
server {
    listen 80;
    server_name _;

    root ${DEPLOY_DIR}/web/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8100;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        client_max_body_size 50m;
    }

    location /auth/ {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_buffer_size 128k;
        proxy_buffers 4 256k;
        proxy_busy_buffers_size 256k;
    }

    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    location = /index.html {
        add_header Cache-Control "no-cache, no-store, must-revalidate";
        add_header Pragma "no-cache";
        add_header Expires "0";
    }

    location / {
        try_files \$uri \$uri/ /index.html;
    }

    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml+rss;
    gzip_min_length 1000;
}
NGINX

sudo ln -sf /etc/nginx/sites-available/skillhub /etc/nginx/sites-enabled/skillhub
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

# Systemd 服务
sudo tee /etc/systemd/system/skillhub-api.service > /dev/null << 'UNIT'
[Unit]
Description=SkillHub API (Uvicorn)
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=${SSH_USER}
WorkingDirectory=${DEPLOY_DIR}
EnvironmentFile=${DEPLOY_DIR}/.env
ExecStart=${DEPLOY_DIR}/.venv/bin/uvicorn \
    skillhub.main:app \
    --host 127.0.0.1 \
    --port 8100 \
    --app-dir ${DEPLOY_DIR}/src \
    --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable skillhub-api
echo "  Nginx + Systemd 配置完成"
REMOTE_SERVICES

  echo ""
  echo "[7/7] 启动中间件和 API..."
  ssh "$SSH_TARGET" "bash -s" << REMOTE_START
set -euo pipefail
cd ${DEPLOY_DIR}

# 加载 .env 供 docker compose 使用
set -a; source .env; set +a

# 启动 Keycloak + Redis
docker compose -f docker-compose.middleware.yml --env-file .env.docker up -d 2>/dev/null || {
  echo "  中间件 compose 文件不存在，跳过（请手动创建）"
}

# 数据库迁移（alembic.ini 默认端口为开发端口，需通过 -x 指定实际地址）
source .venv/bin/activate
source .env
python -m alembic -x "sqlalchemy.url=\${SKILLHUB_DATABASE_URL}" upgrade head 2>/dev/null || echo "  Alembic 迁移跳过或已是最新"

# 启动 API
sudo systemctl restart skillhub-api

echo ""
echo "等待服务就绪..."
sleep 5

echo ""
echo "API 状态:"
sudo systemctl status skillhub-api --no-pager -l 2>/dev/null | head -15

echo ""
echo "中间件状态:"
docker compose -f docker-compose.middleware.yml ps 2>/dev/null || true
REMOTE_START

  echo ""
  echo "============================================"
  echo "  初始化部署完成！"
  echo "============================================"
  echo ""
  echo "  Web:      http://${SERVER_IP}"
  echo "  API:      http://${SERVER_IP}/api/v1/health"
  echo "  Keycloak: http://${SERVER_IP}/auth"
  echo ""
  echo "  后续更新只需: ./deploy-src.sh ${SERVER_IP} ${SSH_USER}"
  echo ""
  exit 0
fi

# ── 常规更新 ─────────────────────────────────────────────────────────────

sync_backend() {
  echo ""
  echo "[rsync] 同步后端源码..."
  rsync -avz --delete "${RSYNC_EXCLUDES[@]}" \
    --exclude='web/' \
    ./ "${SSH_TARGET}:${DEPLOY_DIR}/"

  echo ""
  echo "[restart] 检查依赖变更并重启 API..."
  ssh "$SSH_TARGET" "bash -s" << 'REMOTE_BACKEND'
set -euo pipefail
cd /home/*/skillhub-src
source .venv/bin/activate
source .env

pip install -e . -q 2>/dev/null

python -m alembic -x "sqlalchemy.url=${SKILLHUB_DATABASE_URL}" upgrade head 2>/dev/null || echo "  迁移已是最新"

sudo systemctl restart skillhub-api
sleep 2
echo ""
echo "API 状态:"
sudo systemctl is-active skillhub-api
REMOTE_BACKEND
}

sync_frontend() {
  echo ""
  echo "[rsync] 同步前端源码..."
  rsync -avz --delete \
    --exclude='node_modules' \
    --exclude='dist' \
    --exclude='tsconfig.tsbuildinfo' \
    web/ "${SSH_TARGET}:${DEPLOY_DIR}/web/"

  echo ""
  echo "[build] 服务器端构建前端..."
  ssh "$SSH_TARGET" "bash -s" << REMOTE_FRONTEND
set -euo pipefail
cd ${DEPLOY_DIR}/web
npm install --prefer-offline -q 2>/dev/null || npm install -q
VITE_KEYCLOAK_URL=http://${SERVER_IP}/auth \
VITE_API_BASE_URL=http://${SERVER_IP} \
npm run build
echo "  前端构建完成"
REMOTE_FRONTEND
}

case "$MODE" in
  --backend-only)
    sync_backend
    ;;
  --frontend-only)
    sync_frontend
    ;;
  --full|*)
    sync_backend
    sync_frontend
    ;;
esac

echo ""
echo "============================================"
echo "  部署完成！"
echo "============================================"
echo ""
echo "  Web:      http://${SERVER_IP}"
echo "  API:      http://${SERVER_IP}/api/v1/health"
echo ""
