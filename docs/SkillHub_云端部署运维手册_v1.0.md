# SkillHub 云端部署运维手册 v1.1

> 文档版本: v1.1  
> 创建日期: 2026-03-23  
> 最后更新: 2026-03-24  
> 适用环境: 阿里云 ECS / Ubuntu 22.04 / x86_64

---

## 一、服务器环境概况

### 1.1 硬件与系统

| 项目 | 值 |
|------|-----|
| **服务器 IP** | `8.136.122.123` |
| **SSH 用户** | `guolinlin` |
| **操作系统** | Ubuntu 22.04 LTS |
| **CPU 架构** | x86_64 |
| **CPU 核心** | 2 核 |
| **内存** | 3.5 GB |
| **磁盘** | 40 GB（剩余 ~15 GB） |
| **访问方式** | IP 直连，无域名 |

### 1.2 已有基础设施

| 服务 | 版本 | 端口 | 安装方式 | 备注 |
|------|------|------|---------|------|
| Docker | 29.3.0 | — | apt | 含 Compose v5.1.1 |
| PostgreSQL | 14.22 | 5432 | 原生 apt | **复用**，需创建 skillhub 库 |
| MinIO | — | 9000 | 原生 systemd | **复用**，用户 `hikrobot`，数据 `/data/minio` |
| RSSHub | — | 9464 / 1200 | Node.js | 占 ~245MB |

> **已移除**: TypeDB（已卸载，释放 ~265MB 内存）

### 1.3 已有服务内存占用

| 服务 | 预估内存 |
|------|---------|
| PostgreSQL 14 | ~100 MB |
| MinIO | ~130 MB |
| RSSHub (Node) | ~245 MB |
| OS / 内核 / 其他 | ~500 MB |
| **已用合计** | **~975 MB** |
| **可分配给 SkillHub** | **~1.6 GB** |

---

## 二、部署策略选择

SkillHub 采用**分阶段部署策略**：开发调试期使用源码部署以获得快速迭代能力，功能稳定后切换为 Docker 镜像部署以获得一致性和可移植性。

### 2.1 两种模式对比

| 维度 | 源码部署 ✅ 当前推荐 | Docker 镜像部署 |
|------|---------------------|----------------|
| **适用阶段** | 开发调试、快速迭代 | 版本稳定后的正式发布 |
| **更新耗时** | rsync + restart ≈ **30 秒** | build + save + scp + load ≈ **5-10 分钟** |
| **跨平台** | 服务器直接运行，无需交叉编译 | 需 `--platform linux/amd64` 交叉编译 |
| **调试能力** | 可直接在服务器查看源码、打日志、热改 | 需 `docker exec` 进入容器 |
| **环境一致性** | 依赖服务器本地环境 | 镜像自包含，环境一致 |
| **磁盘占用** | 源码 + venv ≈ 200 MB | 镜像 ≈ 400 MB + tar 传输开销 |
| **部署脚本** | `deploy-src.sh` | `deploy.sh` |

### 2.2 混合策略

两种模式下，**中间件部署方式一致**：

| 组件 | 部署方式 | 说明 |
|------|---------|------|
| PostgreSQL 14 | 原生 apt | 服务器已有，直接复用 |
| MinIO | 原生 systemd | 服务器已有，直接复用 |
| Keycloak 24 | Docker 容器 | JVM 应用，原生安装复杂，保持 Docker |
| Redis 7 | Docker 容器 | 轻量级，保持 Docker |

区别仅在于 **API 后端** 和 **Web 前端** 的运行方式：

- **源码模式**：Python venv 直接运行 Uvicorn + Nginx 原生托管前端静态文件
- **镜像模式**：API 和 Web 各自打包为 Docker 镜像

### 2.3 演进路线

```
阶段 1（当前）    阶段 2              阶段 3
─────────────    ─────────────────    ──────────────────
源码部署          功能稳定后            生产级部署
rsync + restart   切换 Docker 镜像     CI/CD + 镜像仓库
快速迭代           deploy.sh 一键       自动化流水线
```

---

## 三、部署架构

### 3.1 源码部署架构（当前推荐）

```
                        用户浏览器
                            │
                        http://8.136.122.123
                            │
┌───────────────────────────▼──────────────────────────────┐
│                   服务器 8.136.122.123                     │
│                                                           │
│  ┌─────────── 原生进程 ─────────────────────────────────┐ │
│  │                                                      │ │
│  │  Nginx (原生 apt)           ← :80 对外唯一入口        │ │
│  │    ├── /                   → 前端静态文件 (web/dist)  │ │
│  │    ├── /api/               → proxy → 127.0.0.1:8100  │ │
│  │    └── /auth/              → proxy → 127.0.0.1:8080  │ │
│  │                                                      │ │
│  │  Uvicorn (Python venv)      ← :8100 仅 localhost     │ │
│  │    └── /home/guolinlin/skillhub-src/src/skillhub     │ │
│  │                                                      │ │
│  │  PostgreSQL 14 (原生 apt)   ← :5432                  │ │
│  │    ├── database: skillhub                             │ │
│  │    └── schema: keycloak                               │ │
│  │                                                      │ │
│  │  MinIO (原生 systemd)       ← :9000                  │ │
│  │    └── 用户: hikrobot / 数据: /data/minio             │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                           │
│  ┌─────────── Docker Compose（仅中间件）────────────────┐ │
│  │                                                      │ │
│  │  sh-keycloak (Keycloak 24)  ← :8080 映射到 host     │ │
│  │  sh-redis (Redis 7)         ← :6379 映射到 host     │ │
│  └──────────────────────────────────────────────────────┘ │
│                                                           │
│  ┌── 其他服务（与 SkillHub 无关）──┐                       │
│  │  RSSHub      :9464 / :1200      │                       │
│  └─────────────────────────────────┘                       │
└───────────────────────────────────────────────────────────┘
```

### 3.2 Docker 镜像部署架构（稳定发布阶段）

```
                        用户浏览器
                            │
                        http://8.136.122.123
                            │
┌───────────────────────────▼──────────────────────────────┐
│                   服务器 8.136.122.123                     │
│                                                           │
│  ┌───────────────── Docker Compose ────────────────────┐  │
│  │                                                     │  │
│  │  sh-web (Nginx)        ← :80 对外唯一入口           │  │
│  │    ├── /               → React 静态文件             │  │
│  │    ├── /api/           → proxy → sh-api:8100        │  │
│  │    └── /auth/          → proxy → sh-keycloak:8080   │  │
│  │                                                     │  │
│  │  sh-api (FastAPI/Uvicorn)   内存限制 384MB           │  │
│  │    └── 连接 → host PG / host MinIO / sh-redis       │  │
│  │                                                     │  │
│  │  sh-keycloak (Keycloak 24)  内存限制 448MB           │  │
│  │    └── 连接 → host PG:5432 (schema: keycloak)       │  │
│  │                                                     │  │
│  │  sh-redis (Redis 7)         内存限制 64MB            │  │
│  │                                                     │  │
│  └────────────────────┬────────────────────────────────┘  │
│                       │ extra_hosts: host.docker.internal  │
│  ┌────────────────────▼────────────────────────────────┐  │
│  │  PostgreSQL 14 (原生)  :5432                        │  │
│  │  MinIO (原生)  :9000                                 │  │
│  └─────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────┘
```

### 3.3 设计决策

| 决策 | 原因 |
|------|------|
| 复用原生 PostgreSQL，不在 Docker 中再部署 | 节省 ~256MB 内存；PG 14 与 SkillHub 完全兼容 |
| 复用原生 MinIO，不在 Docker 中再部署 | 节省 ~192MB 内存；服务器已有 MinIO systemd 服务（端口 9000） |
| 已卸载 TypeDB | 释放 ~265MB 内存，端口 9000 已由原生 MinIO 使用 |
| 开发阶段采用源码部署 | 避免每次修改都重新 build 镜像 + save + scp，更新耗时从 5-10 分钟降到 30 秒 |
| Keycloak / Redis 保持 Docker | 这两个中间件不随业务迭代变化，Docker 管理更省心 |
| Nginx 统一入口（:80） | 无域名，通过路径区分前端 / API / Keycloak |

### 3.4 内存预算

**源码模式（当前）：**

| 服务 | 内存 | 类型 | 备注 |
|------|-----|------|------|
| Nginx | ~10 MB | 原生 | 纯静态文件 + 反向代理 |
| Uvicorn (API) | ~200 MB | 原生 venv | 无 Docker 开销，实际更省 |
| sh-keycloak | 448 MB | Docker | 认证服务（JVM 已压缩） |
| sh-redis | 64 MB | Docker | maxmemory 48mb |
| **SkillHub 合计** | **~722 MB** | | 比镜像模式省 ~200 MB |
| PostgreSQL 14 | ~100 MB | 原生 | |
| MinIO | ~130 MB | 原生 | |
| RSSHub | ~245 MB | 原生 | |
| OS / 内核 | ~500 MB | 系统 | |
| **总计** | **~1.7 GB** | | 剩余 ~1.8 GB 余量 + Swap |

**镜像模式：**

| 服务 | 内存 | 类型 |
|------|-----|------|
| sh-web (Nginx) | 32 MB | Docker |
| sh-api (FastAPI) | 384 MB | Docker |
| sh-keycloak | 448 MB | Docker |
| sh-redis | 64 MB | Docker |
| **Docker 合计** | **~928 MB** | |

---

## 四、源码部署执行步骤（当前推荐）

> **一键部署脚本**：`./deploy-src.sh 8.136.122.123 guolinlin`  
> 以下手动步骤适用于首次理解流程或调试。

### Step 1 — 服务器环境准备（仅首次执行）

```bash
ssh guolinlin@8.136.122.123

# 1) 安装 Python 3.11
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3.11-dev

# 2) 安装 Node.js 18（用于前端构建）
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# 3) 安装 Nginx
sudo apt install -y nginx

# 4) 创建项目目录
mkdir -p /home/guolinlin/skillhub-src

# 5) 验证
python3.11 --version   # Python 3.11.x
node --version          # v18.x
nginx -v                # nginx/1.x
```

### Step 2 — 服务器 PostgreSQL 准备

```bash
# 创建 skillhub 用户和数据库
sudo -u postgres psql << 'SQL'
CREATE USER skillhub WITH PASSWORD 'skillhub2026';
CREATE DATABASE skillhub OWNER skillhub;
\c skillhub
CREATE SCHEMA keycloak AUTHORIZATION skillhub;
GRANT ALL ON SCHEMA keycloak TO skillhub;
GRANT ALL ON SCHEMA public TO skillhub;
SQL

# 编辑 pg_hba.conf — 允许本机和 Docker 容器连接
PG_HBA=$(sudo -u postgres psql -t -c "SHOW hba_file;" | xargs)
echo "host    skillhub    skillhub    127.0.0.1/32     md5" | sudo tee -a "$PG_HBA"
echo "host    skillhub    skillhub    172.16.0.0/12    md5" | sudo tee -a "$PG_HBA"

# 确保 PostgreSQL 监听所有地址（Keycloak Docker 需要通过 host IP 连接）
PG_CONF=$(sudo -u postgres psql -t -c "SHOW config_file;" | xargs)
sudo sed -i "s/#listen_addresses = 'localhost'/listen_addresses = '*'/" "$PG_CONF"

# 重启 PostgreSQL
sudo systemctl restart postgresql

# 验证
psql -h 127.0.0.1 -U skillhub -d skillhub -c "SELECT 1;"
```

### Step 3 — 中间件 Docker Compose（仅 Keycloak + Redis）

在服务器上创建 `/home/guolinlin/skillhub-src/docker-compose.middleware.yml`：

```yaml
# /home/guolinlin/skillhub-src/docker-compose.middleware.yml
name: skillhub-middleware

services:
  redis:
    image: redis:7-alpine
    container_name: sh-redis
    restart: unless-stopped
    mem_limit: 64m
    command: >
      redis-server
      --maxmemory 48mb
      --maxmemory-policy allkeys-lru
      --appendonly yes
      --requirepass ${REDIS_PASSWORD:-redis2026}
    ports:
      - "127.0.0.1:6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD:-redis2026}", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  keycloak:
    image: quay.io/keycloak/keycloak:24.0
    container_name: sh-keycloak
    restart: unless-stopped
    mem_limit: 448m
    extra_hosts:
      - "host.docker.internal:host-gateway"
    ports:
      - "127.0.0.1:8080:8080"
    environment:
      KEYCLOAK_ADMIN: ${KC_ADMIN:-admin}
      KEYCLOAK_ADMIN_PASSWORD: ${KC_PASSWORD:-admin2026}
      KC_DB: postgres
      KC_DB_URL: jdbc:postgresql://host.docker.internal:5432/skillhub
      KC_DB_USERNAME: skillhub
      KC_DB_PASSWORD: ${PG_PASSWORD:-skillhub2026}
      KC_DB_SCHEMA: keycloak
      KC_HEALTH_ENABLED: "true"
      KC_PROXY_HEADERS: "xforwarded"
      KC_HTTP_RELATIVE_PATH: /auth
      KC_HOSTNAME_URL: http://${PUBLIC_IP}/auth
      KC_HOSTNAME_ADMIN_URL: http://${PUBLIC_IP}/auth
      JAVA_OPTS_APPEND: "-Xms128m -Xmx320m"
    command: start-dev --import-realm --http-relative-path=/auth
    volumes:
      - ./infra/config/keycloak:/opt/keycloak/data/import
    healthcheck:
      test: ["CMD-SHELL", "timeout 10 sh -c \"exec 3<>/dev/tcp/127.0.0.1/8080 && printf 'GET /auth/health/ready HTTP/1.1\\r\\nHost: localhost\\r\\nConnection: close\\r\\n\\r\\n' >&3 && grep -q 'UP' <&3\""]
      interval: 15s
      timeout: 30s
      retries: 15
      start_period: 120s

volumes:
  redis_data:
```

> 与镜像模式的区别：Redis 和 Keycloak 的端口映射到 `127.0.0.1`，供原生进程访问；无需 Docker 网络互通。

### Step 4 — 同步源码到服务器

> 在本地开发机执行

```bash
cd skillhub/

# 同步全部源码（排除无需传输的目录）
rsync -avz --delete \
  --exclude='__pycache__' \
  --exclude='.venv' \
  --exclude='web/node_modules' \
  --exclude='web/dist' \
  --exclude='.git' \
  --exclude='*.tar.gz' \
  --exclude='.coverage' \
  --exclude='.mypy_cache' \
  --exclude='.pytest_cache' \
  --exclude='.ruff_cache' \
  ./ guolinlin@8.136.122.123:/home/guolinlin/skillhub-src/
```

### Step 5 — 后端部署

```bash
ssh guolinlin@8.136.122.123
cd /home/guolinlin/skillhub-src

# 1) 创建虚拟环境（仅首次）
python3.11 -m venv .venv

# 2) 安装依赖
source .venv/bin/activate
pip install -e .

# 3) 创建环境变量文件
# 注意：.env 只放 SKILLHUB_ 前缀变量（Pydantic Settings 会拒绝非前缀变量）
# Docker Compose 中间件变量放 .env.docker
cat > .env << 'EOF'
SKILLHUB_DATABASE_URL=postgresql+asyncpg://skillhub:skillhub2026@127.0.0.1:5432/skillhub
SKILLHUB_REDIS_URL=redis://:redis2026@127.0.0.1:6379/0
SKILLHUB_MINIO_ENDPOINT=127.0.0.1:9000
SKILLHUB_MINIO_ACCESS_KEY=hikrobot
SKILLHUB_MINIO_SECRET_KEY=Hik12345++
SKILLHUB_MINIO_SECURE=false
SKILLHUB_MINIO_PUBLIC_ENDPOINT=http://8.136.122.123:9000
SKILLHUB_KEYCLOAK_URL=http://127.0.0.1:8080/auth
SKILLHUB_KEYCLOAK_REALM=skillhub
SKILLHUB_KEYCLOAK_CLIENT_ID=skillhub-api
SKILLHUB_CORS_ORIGINS=http://8.136.122.123
EOF

cat > .env.docker << 'EOF'
PUBLIC_IP=8.136.122.123
PG_PASSWORD=skillhub2026
REDIS_PASSWORD=redis2026
KC_ADMIN=admin
KC_PASSWORD=admin2026
EOF

# 4) 数据库迁移（alembic.ini 默认端口为开发端口，需通过 -x 指定实际地址）
source .env
python -m alembic -x "sqlalchemy.url=${SKILLHUB_DATABASE_URL}" upgrade head
```

> **重要**：`.env` 和 `.env.docker` 必须分开。Pydantic Settings 的 `env_file = ".env"` 会读取文件中所有键值对，非 `SKILLHUB_` 前缀的变量（如 `PG_PASSWORD`）会触发 `extra_forbidden` 错误。

### Step 6 — 前端构建

```bash
cd /home/guolinlin/skillhub-src/web

# 安装依赖（仅首次或 package.json 变化时）
npm install

# 构建生产版本（注入公网 URL）
VITE_KEYCLOAK_URL=http://8.136.122.123/auth \
VITE_API_BASE_URL=http://8.136.122.123 \
npm run build

# 验证构建产物
ls -lh dist/
```

### Step 7 — Nginx 配置

```bash
# 创建 SkillHub 站点配置
sudo tee /etc/nginx/sites-available/skillhub << 'NGINX'
server {
    listen 80;
    server_name _;

    root /home/guolinlin/skillhub-src/web/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8100;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 50m;
    }

    location /auth/ {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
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
        try_files $uri $uri/ /index.html;
    }

    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml+rss;
    gzip_min_length 1000;
}
NGINX

# 启用站点，移除默认站点
sudo ln -sf /etc/nginx/sites-available/skillhub /etc/nginx/sites-enabled/skillhub
sudo rm -f /etc/nginx/sites-enabled/default

# Nginx 以 www-data 运行，需要目录遍历权限才能读取用户目录下的静态文件
chmod o+x /home/guolinlin
chmod o+x /home/guolinlin/skillhub-src
chmod o+x /home/guolinlin/skillhub-src/web
chmod -R o+rX /home/guolinlin/skillhub-src/web/dist

# 检查配置 & 重载
sudo nginx -t && sudo systemctl reload nginx
```

### Step 8 — Systemd 服务（API 后端）

```bash
# 创建 systemd 服务文件
sudo tee /etc/systemd/system/skillhub-api.service << 'UNIT'
[Unit]
Description=SkillHub API (Uvicorn)
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=guolinlin
WorkingDirectory=/home/guolinlin/skillhub-src
EnvironmentFile=/home/guolinlin/skillhub-src/.env
ExecStart=/home/guolinlin/skillhub-src/.venv/bin/uvicorn \
    skillhub.main:app \
    --host 127.0.0.1 \
    --port 8100 \
    --app-dir /home/guolinlin/skillhub-src/src \
    --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

# 启用并启动
sudo systemctl daemon-reload
sudo systemctl enable skillhub-api
sudo systemctl start skillhub-api

# 查看状态
sudo systemctl status skillhub-api
```

### Step 9 — 启动中间件并配置 Keycloak

```bash
cd /home/guolinlin/skillhub-src

# 启动 Keycloak + Redis（使用中间件专用环境变量）
docker compose -f docker-compose.middleware.yml --env-file .env.docker up -d

# 等待 Keycloak 就绪（约 60-90 秒）
echo "等待 Keycloak 启动..."
for i in $(seq 1 12); do
  if curl -sf http://127.0.0.1:8080/auth/health/ready | grep -q UP; then
    echo "Keycloak 已就绪"
    break
  fi
  echo "  等待中... ($i/12)"
  sleep 10
done

# 配置 Keycloak 允许 HTTP（开发环境）
docker exec sh-keycloak /opt/keycloak/bin/kcadm.sh \
  config credentials --server http://127.0.0.1:8080/auth --realm master --user admin --password admin2026
docker exec sh-keycloak /opt/keycloak/bin/kcadm.sh update realms/master -s sslRequired=NONE
docker exec sh-keycloak /opt/keycloak/bin/kcadm.sh update realms/skillhub -s sslRequired=NONE
```

### Step 10 — 验证

```bash
# 前端页面
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://8.136.122.123/

# API 健康检查
curl -s http://8.136.122.123/api/v1/health

# Keycloak
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://8.136.122.123/auth/

# API 进程
sudo systemctl status skillhub-api --no-pager

# 中间件容器
docker compose -f docker-compose.middleware.yml ps
```

**预期结果：**

| URL | 预期响应 |
|-----|---------|
| `http://8.136.122.123/` | HTTP 200，返回 React 前端页面 |
| `http://8.136.122.123/api/v1/health` | HTTP 200，JSON 健康信息 |
| `http://8.136.122.123/auth/` | HTTP 200，Keycloak 欢迎页 |

---

## 五、源码模式 — 日常更新流程

代码修改后，更新云端只需 **rsync + restart**，耗时约 30 秒。

### 5.1 更新后端（最常用）

```bash
# === 本地执行 ===
cd skillhub/

# 同步变更的源码
rsync -avz --delete \
  --exclude='__pycache__' --exclude='.venv' \
  --exclude='web/node_modules' --exclude='web/dist' \
  --exclude='.git' --exclude='*.tar.gz' \
  ./ guolinlin@8.136.122.123:/home/guolinlin/skillhub-src/

# 重启 API 服务
ssh guolinlin@8.136.122.123 "sudo systemctl restart skillhub-api"
```

或使用一键脚本：

```bash
./deploy-src.sh 8.136.122.123 guolinlin --backend-only
```

### 5.2 更新前端

```bash
# === 本地执行 ===
cd skillhub/

# 同步前端源码
rsync -avz --delete \
  --exclude='node_modules' --exclude='dist' \
  web/ guolinlin@8.136.122.123:/home/guolinlin/skillhub-src/web/

# 服务器端重新构建
ssh guolinlin@8.136.122.123 << 'REMOTE'
cd /home/guolinlin/skillhub-src/web
npm install
VITE_KEYCLOAK_URL=http://8.136.122.123/auth \
VITE_API_BASE_URL=http://8.136.122.123 \
npm run build
REMOTE
```

或使用一键脚本：

```bash
./deploy-src.sh 8.136.122.123 guolinlin --frontend-only
```

### 5.3 全量更新（后端 + 前端 + 迁移）

```bash
./deploy-src.sh 8.136.122.123 guolinlin
```

### 5.4 仅数据库迁移

```bash
ssh guolinlin@8.136.122.123 << 'REMOTE'
cd /home/guolinlin/skillhub-src
source .venv/bin/activate
python -m alembic upgrade head
REMOTE
```

### 5.5 依赖变更时

当 `pyproject.toml` 或 `web/package.json` 有变更时：

```bash
# 后端依赖更新
ssh guolinlin@8.136.122.123 << 'REMOTE'
cd /home/guolinlin/skillhub-src
source .venv/bin/activate
pip install -e .
sudo systemctl restart skillhub-api
REMOTE

# 前端依赖更新
ssh guolinlin@8.136.122.123 << 'REMOTE'
cd /home/guolinlin/skillhub-src/web
npm install
VITE_KEYCLOAK_URL=http://8.136.122.123/auth \
VITE_API_BASE_URL=http://8.136.122.123 \
npm run build
REMOTE
```

---

## 六、Docker 镜像部署执行步骤（稳定发布阶段）

> 当功能基本稳定、不再频繁修改时，切换为镜像部署以获得环境一致性。  
> 一键部署脚本：`./deploy.sh 8.136.122.123 guolinlin`

### Step 1 — 服务器配置 Docker 镜像加速

```bash
ssh guolinlin@8.136.122.123

sudo tee /etc/docker/daemon.json << 'EOF'
{
  "registry-mirrors": [
    "https://mirror.ccs.tencentyun.com",
    "https://docker.mirrors.ustc.edu.cn"
  ]
}
EOF

sudo systemctl restart docker
docker pull hello-world
```

### Step 2 — 服务器 PostgreSQL 准备

同第四章 Step 2。

### Step 3 — 本地构建 amd64 镜像

> 在本地开发机（Mac）上执行

```bash
cd skillhub/

# 构建后端镜像（交叉编译为 amd64）
docker build --platform linux/amd64 -t skillhub-api:latest -f Dockerfile .

# 构建前端镜像（交叉编译为 amd64，注入服务器 IP）
docker build --platform linux/amd64 -t skillhub-web:latest \
  --build-arg VITE_KEYCLOAK_URL="http://8.136.122.123/auth" \
  --build-arg VITE_API_BASE_URL="http://8.136.122.123" \
  -f web/Dockerfile ./web

# 导出为 tar.gz
mkdir -p /tmp/skillhub-deploy
docker save skillhub-api:latest | gzip > /tmp/skillhub-deploy/skillhub-api.tar.gz
docker save skillhub-web:latest | gzip > /tmp/skillhub-deploy/skillhub-web.tar.gz

ls -lh /tmp/skillhub-deploy/
```

### Step 4 — 传输镜像到服务器

```bash
scp /tmp/skillhub-deploy/skillhub-api.tar.gz guolinlin@8.136.122.123:/home/guolinlin/skillhub/
scp /tmp/skillhub-deploy/skillhub-web.tar.gz guolinlin@8.136.122.123:/home/guolinlin/skillhub/

ssh guolinlin@8.136.122.123 << 'REMOTE'
cd /home/guolinlin/skillhub
docker load < skillhub-api.tar.gz
docker load < skillhub-web.tar.gz
rm -f skillhub-api.tar.gz skillhub-web.tar.gz
docker images | grep skillhub
REMOTE
```

### Step 5 — 部署配置文件

**5.1 docker-compose.yml** — 参见 `docker-compose.prod.yml`

**5.2 .env**

```bash
# /home/guolinlin/skillhub/.env
PUBLIC_IP=8.136.122.123
PG_PASSWORD=skillhub2026
REDIS_PASSWORD=redis2026
MINIO_USER=hikrobot
MINIO_PASSWORD=Hik12345++
KC_ADMIN=admin
KC_PASSWORD=admin2026
```

**5.3 Keycloak Realm 配置**

Keycloak realm 文件已在 `infra/config/keycloak/skillhub-realm.json`，包含：
- Realm: `skillhub`
- Client: `skillhub-api`（后端 confidential client）
- Client: `skillhub-web`（前端 public client）
- 测试用户: `admin/admin123`、`developer/dev123`

### Step 6 — 启动服务

```bash
ssh guolinlin@8.136.122.123
cd /home/guolinlin/skillhub

docker compose down 2>/dev/null
docker compose pull redis keycloak
docker compose up -d
docker compose logs -f keycloak
# Keycloak 就绪后 Ctrl+C
docker compose run --rm migrate
docker compose ps
```

### Step 7 — 验证

同第四章 Step 10。

### 镜像模式更新应用

```bash
# === 本地执行 ===
cd skillhub/

# 1. 重新构建镜像
docker build --platform linux/amd64 -t skillhub-api:latest -f Dockerfile .
docker build --platform linux/amd64 -t skillhub-web:latest \
  --build-arg VITE_KEYCLOAK_URL="http://8.136.122.123/auth" \
  --build-arg VITE_API_BASE_URL="http://8.136.122.123" \
  -f web/Dockerfile ./web

# 2. 导出
docker save skillhub-api:latest | gzip > /tmp/skillhub-api.tar.gz
docker save skillhub-web:latest | gzip > /tmp/skillhub-web.tar.gz

# 3. 传输
scp /tmp/skillhub-api.tar.gz /tmp/skillhub-web.tar.gz guolinlin@8.136.122.123:/home/guolinlin/skillhub/

# === 服务器执行 ===
ssh guolinlin@8.136.122.123
cd /home/guolinlin/skillhub

docker load < skillhub-api.tar.gz
docker load < skillhub-web.tar.gz
rm -f skillhub-api.tar.gz skillhub-web.tar.gz
docker compose up -d api web
docker compose run --rm migrate
```

---

## 七、运维操作

### 7.1 源码模式常用命令

```bash
# 查看 API 服务状态
sudo systemctl status skillhub-api

# 查看 API 日志（实时）
sudo journalctl -u skillhub-api -f --no-pager

# 重启 API
sudo systemctl restart skillhub-api

# 查看中间件状态
cd /home/guolinlin/skillhub-src
docker compose -f docker-compose.middleware.yml --env-file .env.docker ps

# 查看 Keycloak 日志
docker compose -f docker-compose.middleware.yml --env-file .env.docker logs -f keycloak

# 重启中间件
docker compose -f docker-compose.middleware.yml --env-file .env.docker restart keycloak

# 查看 Nginx 日志
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log

# 重载 Nginx 配置
sudo nginx -t && sudo systemctl reload nginx

# 查看整体内存使用
free -h
docker stats --no-stream
```

### 7.2 镜像模式常用命令

```bash
cd /home/guolinlin/skillhub

docker compose ps
docker compose logs -f --tail=50
docker compose logs -f api
docker compose restart api
docker compose down
docker compose up -d
docker stats --no-stream
```

### 7.3 数据备份

```bash
# PostgreSQL 备份
mkdir -p /home/guolinlin/backups
sudo -u postgres pg_dump skillhub > /home/guolinlin/backups/skillhub_$(date +%Y%m%d).sql

# MinIO 数据备份（原生，数据目录 /data/minio）
sudo tar czf /home/guolinlin/backups/minio_$(date +%Y%m%d).tar.gz -C /data/minio .

# Redis 数据备份
docker run --rm -v skillhub-middleware_redis_data:/data -v /home/guolinlin/backups:/backup \
  alpine tar czf /backup/redis_$(date +%Y%m%d).tar.gz -C /data .
```

### 7.4 磁盘清理

```bash
docker system prune -f
docker image prune -a -f
```

### 7.5 从源码模式切换到镜像模式

当功能稳定后，执行以下步骤切换：

```bash
# 1. 停止源码模式的服务
sudo systemctl stop skillhub-api
sudo systemctl disable skillhub-api
docker compose -f docker-compose.middleware.yml down

# 2. 恢复 Nginx 默认配置（镜像模式由 Docker Nginx 接管 :80）
sudo rm -f /etc/nginx/sites-enabled/skillhub
sudo systemctl stop nginx

# 3. 按第六章执行镜像部署
cd /home/guolinlin/skillhub
docker compose up -d
```

### 7.6 从镜像模式回退到源码模式

```bash
# 1. 停止镜像模式
cd /home/guolinlin/skillhub
docker compose down

# 2. 恢复源码模式
sudo systemctl start skillhub-api
sudo ln -sf /etc/nginx/sites-available/skillhub /etc/nginx/sites-enabled/skillhub
sudo systemctl start nginx
cd /home/guolinlin/skillhub-src
docker compose -f docker-compose.middleware.yml up -d
```

---

## 八、故障排查

### 8.1 源码模式 — API 启动失败

```bash
# 查看详细错误
sudo journalctl -u skillhub-api -n 50 --no-pager

# 手动运行排查
cd /home/guolinlin/skillhub-src
source .venv/bin/activate
source .env
uvicorn skillhub.main:app --host 127.0.0.1 --port 8100 --app-dir src

# 常见原因：
# - 依赖未安装 → pip install -e .
# - 数据库连接失败 → 检查 .env 中 DATABASE_URL
# - 端口被占用 → ss -tlnp | grep 8100
```

### 8.2 源码模式 — 前端 404

```bash
# 检查构建产物是否存在
ls -la /home/guolinlin/skillhub-src/web/dist/

# 检查 Nginx 配置
sudo nginx -t
cat /etc/nginx/sites-enabled/skillhub

# 检查 Nginx 错误日志
sudo tail -20 /var/log/nginx/error.log
```

### 8.3 Keycloak OOM

```bash
# 症状：sh-keycloak 反复重启
docker logs sh-keycloak --tail 20

# 查看内存
docker stats --no-stream
free -h

# 应急：临时释放内存（停止 RSSHub 释放 ~245MB）
kill $(pgrep -f "RSSHub")
docker restart sh-keycloak
```

### 8.4 数据库连接失败

```bash
# 检查 PG 监听地址
sudo -u postgres psql -c "SHOW listen_addresses;"

# 检查 pg_hba.conf
PG_HBA=$(sudo -u postgres psql -t -c "SHOW hba_file;" | xargs)
grep -E "127|172" "$PG_HBA"

# 源码模式：测试本地连接
psql "postgresql://skillhub:skillhub2026@127.0.0.1:5432/skillhub" -c "SELECT 1;"

# Docker 模式：测试 Docker 网络连接
docker run --rm --add-host host.docker.internal:host-gateway postgres:16-alpine \
  psql "postgresql://skillhub:skillhub2026@host.docker.internal:5432/skillhub" -c "SELECT 1;"
```

### 8.5 前端无法连接后端（镜像模式）

```bash
docker exec sh-web cat /etc/nginx/conf.d/default.conf
docker exec sh-web curl -s http://api:8100/api/v1/health
docker exec sh-web curl -s http://keycloak:8080/auth/realms/skillhub
```

---

## 九、账号信息

| 服务 | 用户名 | 密码 | 用途 |
|------|--------|------|------|
| SSH | guolinlin | SSH Key | 服务器登录 |
| PostgreSQL | skillhub | skillhub2026 | 应用数据库 |
| Keycloak Admin | admin | admin2026 | Keycloak 管理 |
| Keycloak 测试用户 | admin | admin123 | 管理员角色 |
| Keycloak 测试用户 | developer | dev123 | 开发者角色 |
| MinIO（原生） | hikrobot | Hik12345++ | 对象存储管理 |
| Redis | — | redis2026 | 缓存（requirepass） |

> **安全提醒**：以上为开发/演示环境密码，生产环境部署时务必更换强密码。

---

## 十、风险与降级方案

| 风险 | 概率 | 影响 | 降级方案 |
|------|------|------|---------|
| Keycloak OOM | 中 | 认证不可用 | 临时停止 RSSHub 释放内存 (~245MB) |
| Docker 镜像加速器不稳定 | 低 | 无法拉取中间件镜像 | 本地 `docker pull --platform linux/amd64` 后 save/scp 传输 |
| PG 14 vs PG 16 兼容性 | 极低 | 迁移脚本失败 | SkillHub 未使用 PG16 特性，14 完全兼容 |
| 磁盘空间不足 | 低 | 服务异常 | 定期 `docker system prune` + 清理日志 |
| 80 端口安全组未开放 | — | 外部无法访问 | 阿里云控制台 → 安全组 → 放行 TCP 80 |
| 源码模式服务器 Python 版本不对 | 低 | API 无法启动 | `python3.11 --version` 确认，必要时 apt 安装 |

---

## 十一、阿里云安全组配置

确保以下端口在安全组中放行：

| 端口 | 协议 | 用途 |
|------|------|------|
| 22 | TCP | SSH 登录 |
| 80 | TCP | SkillHub Web（唯一对外端口） |

> 其他端口（5432, 6379, 8080, 9000 等）**不需要对外开放**，仅在 Docker 内部网络或 localhost 使用。
