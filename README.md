# SkillHub

> AI Agent Skill 注册中心与依赖管理平台 — Cursor & Claude Code 统一 Skill 生态

## 项目简介

SkillHub 为 Cursor 和 Claude Code 用户提供统一的 Skill 注册、发现、安装和依赖管理服务：

- **注册中心**：Skill 发布、版本管理、全文搜索（PostgreSQL tsvector + GIN）
- **依赖引擎**：DAG 拓扑排序、semver 约束匹配、冲突检测
- **CLI 工具**：`skillhub-cli` — install / publish / search / login 等命令
- **Web 市场**：Marketplace 首页、详情页、OIDC 登录、统计面板

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | FastAPI 0.115+ / SQLAlchemy 2.0 / Pydantic 2.0 / Uvicorn |
| CLI | Click 8.1 / Rich / httpx / keyring |
| 前端 | React 19 / Ant Design 5 / Vite 6 / TypeScript |
| 依赖引擎 | Python graphlib / semver |
| 数据库 | PostgreSQL 16 (tsvector + GIN FTS) |
| 缓存 | Redis 7 |
| 对象存储 | MinIO |
| 认证 | Keycloak 24.0 (OIDC + Device Auth Grant) |

## 开发环境搭建

### 前置条件

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (Python 包管理器)
- Node.js 18+ & pnpm
- Docker & Docker Compose

### 1. 启动基础设施

```bash
docker compose -f skillhub/infra/docker-compose.yml up -d
```

端口规划（2xxxx 系列，避免与 AMR 项目冲突）：

| 服务 | 端口 |
|------|------|
| PostgreSQL | 25432 |
| Redis | 26379 |
| MinIO API / Console | 29000 / 29001 |
| Keycloak | 28080 |

### 2. 安装后端依赖

```bash
cd skillhub
uv sync --extra dev
```

### 3. 运行数据库迁移

```bash
cd skillhub
uv run alembic upgrade head
```

### 4. 启动后端服务

```bash
cd skillhub
uv run uvicorn skillhub.main:app --reload --port 8100
```

### 5. 安装前端依赖并启动

```bash
cd skillhub/web
pnpm install
pnpm dev
```

### 6. 安装 CLI

```bash
cd skillhub/cli
uv sync
uv run skillhub-cli --version
```

## 常用命令

```bash
# 后端
uv run ruff check src/ tests/           # Lint
uv run pytest                            # 测试
uv run alembic revision --autogenerate -m "description"  # 新迁移
uv run alembic upgrade head              # 应用迁移

# 前端
cd web && pnpm build                     # 构建
cd web && pnpm dev                       # 开发服务器

# 基础设施
docker compose -f skillhub/infra/docker-compose.yml ps     # 查看状态
docker compose -f skillhub/infra/docker-compose.yml down    # 停止
docker compose -f skillhub/infra/docker-compose.yml down -v # 停止并清理数据
```

## 项目结构

```
skillhub/
├── src/skillhub/          # 后端 FastAPI 应用
│   ├── api/v1/            # API 路由
│   ├── core/              # 核心工具（MinIO 初始化等）
│   ├── models/            # SQLAlchemy ORM 模型
│   ├── pkg/               # Skill 包格式模块
│   │   ├── domain/        # 包 schema 定义
│   │   └── infrastructure/# tar 打包工具
│   ├── dep/               # 依赖解析引擎
│   │   ├── domain/        # DAG + semver
│   │   └── application/   # Resolver
│   ├── config.py          # 配置
│   └── main.py            # FastAPI 入口
├── cli/                   # CLI 工具 (Click)
├── web/                   # React 前端
├── alembic/               # 数据库迁移
├── infra/                 # Docker Compose + Keycloak realm
└── tests/                 # 测试
```
