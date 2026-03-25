# Phase 1：基础设施与脚手架（Week 1）

> **Sprint**: W1  
> **任务包**: SH-01 ~ SH-04  
> **追溯基线**: `docs/skillhub/se/Master_RTM.json`  
> **上级计划**: [`../README.md`](../README.md)

## 阶段目标

完成 SkillHub MVP 的工程底座：Python + React **单体仓库骨架**可本地构建与测试；**Docker Compose** 拉起 PostgreSQL 16、Redis 7、MinIO、Keycloak 24.0；**Alembic** 完成核心表结构与 FTS（tsvector + GIN）迁移；**Keycloak skillhub Realm** 与 **FastAPI 聚合健康检查**就绪，支撑后续 Phase 2~4 的业务开发。

## 技术栈（本阶段约束）

| 组件 | 版本 / 选型 |
|------|-------------|
| 运行时 | Python 3.11+ |
| API | FastAPI 0.115+ |
| ORM / 迁移 | SQLAlchemy 2.0、Alembic |
| CLI | Click 8.1 |
| 前端 | React 19、Vite（pnpm） |
| 数据与中间件 | PostgreSQL 16、Redis 7、MinIO |
| 认证 | Keycloak 24.0 |

## 子系统映射

| 子系统 | 说明 | Phase 1 涉及任务 |
|--------|------|------------------|
| SS-API | FastAPI 后端 | SH-01、SH-03、SH-04 |
| SS-CLI | Click CLI | SH-01 |
| SS-WEB | React 前端 | SH-01 |
| SS-PKG | Skill 包格式 | SH-01 |
| SS-DEP | 依赖引擎 | SH-01 |
| SS-AUTH | Keycloak / OIDC | SH-04 |
| SS-INFRA | PG + Redis + MinIO + Keycloak 容器 | SH-02、SH-03 |

## 任务列表

| ID | 标题 | 依赖 | 状态 |
|----|------|------|:----:|
| [SH-01](./SH-01.md) | Monorepo 项目骨架 | — | ⬜ |
| [SH-02](./SH-02.md) | Docker Compose 基础设施 | SH-01 | ⬜ |
| [SH-03](./SH-03.md) | 数据模型与 Alembic 迁移 | SH-02 | ⬜ |
| [SH-04](./SH-04.md) | Keycloak Realm 配置 + 健康检查 | SH-02 | ⬜ |

> **说明**: SH-03 与 SH-04 均依赖 SH-02；SH-04 可与 SH-03 **并行**开展（需在合并前约定环境变量与 compose 挂载路径一致）。

## 阶段完成定义（Definition of Done）

- [ ] 五个 Python 子包 + `skillhub-web` 可通过文档完成本地安装与 `uv run pytest`、`pnpm build`
- [ ] `docker compose up -d` 后 postgres / redis / minio / keycloak 均为 **healthy**
- [ ] `alembic upgrade head` 成功，且 `alembic check` 无待执行迁移
- [ ] Keycloak `skillhub` Realm 可通过 `realm-export.json` 自动导入；测试账号可用
- [ ] `GET /health` 返回各依赖组件健康状态（含 self、postgres、redis、minio、keycloak）

## 风险与注意事项

- Python 版本须满足 **3.11+**；团队环境不一致时以 Docker 或 `uv` 锁版本为准。
- Keycloak Device Authorization Grant 与 PKCE 配置项较多，**以可导入的 `realm-export.json` 为单一事实来源**，避免手工漂移。
- PostgreSQL FTS 中文分词能力有限，Phase 1 以实现 **schema + GIN 索引**为主，分词策略可在 Phase 2 与搜索 API 一并调优。
