# W1 DS 快照 — 基础设施与脚手架

## Design Specification Snapshot

**批次**: W1（SH-01 ~ SH-04 合并）
**版本**: V1.0
**日期**: 2026-03-22
**状态**: Baselined

---

## 1. 概述

本文档对 W1 批次覆盖的 9 条 DR（US-101/102/103/201/351/601/602/603/701）进行子系统需求（DS）分解，按 7 个子系统分配共 **19 条 DS**。W1 聚焦基础设施与脚手架，为后续 Phase 2~4 的业务功能实现提供可运行的代码库和数据层基线。

### 追溯链

```
OR (用户故事目标)
 └─ DR (功能需求 / User Story)
     └─ DS (子系统需求 — 本文档)
         └─ MOD (模块实现 — P5 编码产出)
```

### DR 覆盖矩阵

| DR ID   | 标题               | OR ID  | W1 覆盖范围                                     |
|---------|-------------------|--------|------------------------------------------------|
| US-101  | 发布 Skill 到注册中心 | OR-1.1 | 数据表 + MinIO bucket + 包格式模块骨架            |
| US-102  | 发布新版本           | OR-1.1 | skill_versions 表 + tar 工具 + SHA-256           |
| US-103  | Skill 包格式规范      | OR-1.1 | SkillManifest Pydantic Schema + DDD 分层         |
| US-201  | 全文搜索 Skill        | OR-2.1 | search_vector tsvector 列 + GIN 索引（查询在 W2） |
| US-351  | 声明 Skill 依赖       | OR-4.1 | DAG + semver + resolver 骨架 + skill_dependencies |
| US-601  | CLI 登录             | OR-5.1 | Keycloak CLI 客户端 Device Grant 配置             |
| US-602  | Web 登录             | OR-5.1 | Keycloak Web 客户端 PKCE 配置                     |
| US-603  | 基本 RBAC 权限        | OR-5.1 | 4 级 Realm Roles + VIEWER 默认角色 + users 表     |
| US-701  | 记录下载事件          | OR-6.1 | download_logs 表 + 索引                          |

---

## 2. DS 分解 — 按子系统

### 2.1 SS-PKG（包格式与兼容层）

| DS ID       | 标题                          | 来源 DR       | 描述                                                                                      | 验证方式 |
|-------------|------------------------------|---------------|------------------------------------------------------------------------------------------|---------|
| DS-PKG-001  | SkillManifest Pydantic Schema | US-103        | 定义 `SkillManifest` Pydantic v2 模型，必填 name/version/description，可选 authors/license/keywords/platforms/dependencies/entry_point/min_python，name 正则 `^[a-z0-9_-]+(/[a-z0-9_-]+)?$` | UT      |
| DS-PKG-002  | tar.gz 打包与解包工具          | US-101, US-102 | `pack_skill(source_dir) → (bytes, sha256)`：排序打包 `.tar.gz`；`unpack_skill(archive, dest) → None`：安全解包到目标目录 | UT      |
| DS-PKG-003  | SHA-256 校验和计算             | US-101        | `compute_sha256(data: bytes) → str`：纯函数，支持包完整性验证链路                            | UT      |

### 2.2 SS-DEP（依赖解析引擎）

| DS ID       | 标题                          | 来源 DR  | 描述                                                                                      | 验证方式 |
|-------------|------------------------------|----------|------------------------------------------------------------------------------------------|---------|
| DS-DEP-001  | DAG 拓扑排序与循环检测          | US-351   | `DependencyGraph`：`add_dependency(A, B)`、`resolve() → list[str]` 拓扑序、`CycleError` 异常 | UT      |
| DS-DEP-002  | Semver 版本约束匹配            | US-351   | `parse_version(str) → tuple`、`satisfies(version, constraint) → bool`；支持 `^`/`~`/`>=`/`<`/`==` 操作符 | UT      |
| DS-DEP-003  | 依赖解析器编排                 | US-351   | `DependencyResolver`：接受 `{name: {version: str, deps: list}}` 注册表，返回拓扑排序安装计划 + 版本匹配；调用 DS-DEP-001 和 DS-DEP-002 | UT      |

### 2.3 SS-INFRA（基础设施层）

| DS ID         | 标题                              | 来源 DR                              | 描述                                                                                      | 验证方式     |
|---------------|----------------------------------|--------------------------------------|------------------------------------------------------------------------------------------|-------------|
| DS-INFRA-001  | 6 核心表 DDL                       | US-101/102/201/351/701/603           | `skills`(含 display_name/category/status)、`skill_versions`(含 s3_key/checksum_sha256/skill_meta JSONB/file_size/published_at)、`skill_dependencies`(含 resolved_version_id)、`users`(含 avatar_url)、`download_logs`(含 user_id FK + version_id FK + 复合索引)、`tags` + `skill_tags` 关联表 | Migration   |
| DS-INFRA-002  | search_vector tsvector + GIN 索引  | US-201                               | `skills.search_vector` TSVECTOR 列 + `ix_skills_search_vector` GIN 索引；更新策略推迟到 W2    | Migration   |
| DS-INFRA-003  | MinIO bucket 自动创建              | US-101, US-102                       | `ensure_buckets()` 在 FastAPI lifespan 启动时创建 `skillhub-packages` bucket（幂等）         | Integration |
| DS-INFRA-004  | Alembic 迁移基线                   | US-101/102/201/351/701/603           | autogenerate 迁移脚本覆盖 7 表 + 10 索引，`alembic upgrade head` 可重复执行                   | Integration |
| DS-INFRA-005  | Docker Compose 4 服务栈            | 横切                                 | PG16:25432 / Redis7:26379 / MinIO:29000,29001 / Keycloak24:28080 + healthcheck + named volumes | Integration |

### 2.4 SS-API（后端 API 服务）

| DS ID       | 标题                              | 来源 DR                       | 描述                                                                                      | 验证方式 |
|-------------|----------------------------------|-------------------------------|------------------------------------------------------------------------------------------|---------|
| DS-API-001  | 聚合 /health 端点                  | 运维使能（横切）                | `GET /api/v1/health` 探测 PG(`SELECT 1`)、Redis(`PING`)、MinIO(`bucket_exists`)、Keycloak(`/health/ready`)，返回 `{status, checks}` | UT + IT |
| DS-API-002  | SQLAlchemy 2.0 ORM 模型            | US-101/102/201/351/701/603    | 使用 `Mapped[...]` + `mapped_column` 风格定义 6 实体 + 1 关联表，含 `TimestampMixin`、relationship、FK constraints | UT      |
| DS-API-003  | FastAPI Lifespan Hook              | US-101, US-102                | 通过 `@asynccontextmanager` lifespan 事件调用 `ensure_buckets()` 和未来的初始化逻辑            | IT      |

### 2.5 SS-AUTH（认证与授权）

| DS ID        | 标题                              | 来源 DR          | 描述                                                                                      | 验证方式      |
|--------------|----------------------------------|------------------|------------------------------------------------------------------------------------------|--------------|
| DS-AUTH-001  | Keycloak skillhub Realm 配置       | US-601, US-602   | `skillhub-realm.json` 定义 realm + 3 clients (web/cli/api) + import volume mount           | Inspection   |
| DS-AUTH-002  | OIDC 客户端配置                    | US-601, US-602   | Web: Authorization Code + PKCE + redirect URIs；CLI: Device Authorization Grant；API: bearer-only service | Inspection   |
| DS-AUTH-003  | 4 级 RBAC + VIEWER 默认角色        | US-603           | `ADMIN` / `TEAM_LEAD` / `DEVELOPER` / `VIEWER` Realm Roles；`defaultRole: VIEWER`；2 测试用户 | Inspection   |

### 2.6 SS-CLI（CLI 工具 — W1 脚手架）

| DS ID       | 标题                    | 来源 DR  | 描述                                                          | 验证方式 |
|-------------|------------------------|----------|--------------------------------------------------------------|---------|
| DS-CLI-001  | CLI 应用骨架             | 横切使能  | Click 入口 `cli.py` + `--version` + DDD 分层目录预留            | UT      |

### 2.7 SS-WEB（Web 前端 — W1 脚手架）

| DS ID       | 标题                        | 来源 DR  | 描述                                                          | 验证方式      |
|-------------|----------------------------|----------|--------------------------------------------------------------|--------------|
| DS-WEB-001  | React + Vite 前端骨架        | 横切使能  | Marketplace + SkillDetail 页面骨架 + Layout 组件 + 路由配置      | Build Pass   |

---

## 3. DR → DS 追溯矩阵

| DR ID   | DS 分配                                                                                     |
|---------|--------------------------------------------------------------------------------------------|
| US-101  | DS-PKG-002, DS-PKG-003, DS-INFRA-001, DS-INFRA-003, DS-INFRA-004, DS-API-002, DS-API-003  |
| US-102  | DS-PKG-002, DS-INFRA-001, DS-INFRA-004, DS-API-002, DS-API-003                             |
| US-103  | DS-PKG-001                                                                                  |
| US-201  | DS-INFRA-001, DS-INFRA-002, DS-INFRA-004, DS-API-002                                       |
| US-351  | DS-DEP-001, DS-DEP-002, DS-DEP-003, DS-INFRA-001, DS-INFRA-004, DS-API-002                 |
| US-601  | DS-AUTH-001, DS-AUTH-002                                                                     |
| US-602  | DS-AUTH-001, DS-AUTH-002                                                                     |
| US-603  | DS-AUTH-003, DS-INFRA-001, DS-INFRA-004, DS-API-002                                         |
| US-701  | DS-INFRA-001, DS-INFRA-004, DS-API-002                                                      |

---

## 4. 变更影响分析

本批次为 SkillHub 首批 DS，无历史 DS 冲突。

| 影响项       | 结论                                                          |
|-------------|--------------------------------------------------------------|
| 已有 DS 冲突 | 无（`ds_items` 此前为空）                                       |
| 子系统耦合   | SS-API ↔ SS-INFRA 通过 ORM 模型耦合，符合分层架构设计             |
| 前向依赖     | W2+ 需消费本批次 DS 实现的表结构和包格式，不得破坏兼容              |
| 推迟项       | search_vector 更新策略、CLI 业务命令、Web 业务页面推迟到后续批次     |

---

## 5. Gate 3 检查

| 检查项                        | 结果 |
|------------------------------|------|
| 每条 DR 至少 1 个 DS           | PASS（9 DR → 19 DS，最少 1 条 DS） |
| 追溯完整（DR→DS 无断链）        | PASS |
| 无孤岛 DS（每条 DS 有源 DR）    | PASS |
| DS 分配覆盖所有相关子系统        | PASS |
| 变更影响分析完成                | PASS |
