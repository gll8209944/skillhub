# Phase 2：后端 API 与依赖引擎（Week 2）

> **Sprint**: W2  
> **任务包**: SH-05 ~ SH-09  
> **追溯基线**: `docs/skillhub/se/Master_RTM.json`  
> **上级计划**: [`../README.md`](../README.md)

## 阶段目标

交付 SkillHub MVP 的 **后端业务能力**：Skill 的 **完整 REST API**（CRUD、版本发布、元数据更新）、**MinIO 包存储** 与 **PostgreSQL 全文搜索**（tsvector + GIN）、**Keycloak JWT 校验与 RBAC**、**纯 Python 依赖解析引擎**（DAG、semver、冲突与环检测），以及 **依赖/marketplace API**、`marketplace.json` 聚合与下载统计。**本阶段结束时，所有对外 API 端点均有自动化测试覆盖**（集成测试为主，依赖引擎以单元测试为主）。

## 技术栈（本阶段约束）

| 组件 | 版本 / 选型 |
|------|-------------|
| API | FastAPI 0.115+ |
| 数据校验 | Pydantic 2.0 |
| ORM | SQLAlchemy 2.0 async |
| 数据库 | PostgreSQL 16（tsvector + GIN） |
| 缓存 | Redis 7 |
| 对象存储 | MinIO（S3 兼容） |
| 认证 | Keycloak 24.0；PyJWT + cryptography（RS256 / JWKS） |
| 依赖解析 | `graphlib.TopologicalSorter`、`python-semver` |

## 子系统映射

| 子系统 | 说明 | Phase 2 涉及任务 |
|--------|------|------------------|
| SS-API | FastAPI 路由与用例编排 | SH-05、SH-06、SH-07、SH-09 |
| SS-PKG | skill.json / tarball 校验与存储路径 | SH-05、SH-06 |
| SS-INFRA | PG、Redis、MinIO 客户端与缓存策略 | SH-05、SH-06、SH-09 |
| SS-AUTH | JWT 中间件、RBAC、请求身份 | SH-07 |
| SS-DEP | 依赖解析、冲突与环检测 | SH-08、SH-09 |

## 任务列表

| ID | 标题 | 依赖 | 状态 |
|----|------|------|:----:|
| [SH-05](./SH-05.md) | Skill CRUD + 版本管理 API | SH-03 | ⬜ |
| [SH-06](./SH-06.md) | MinIO 存储 + 全文搜索 | SH-03 | ⬜ |
| [SH-07](./SH-07.md) | JWT 认证中间件 + RBAC | SH-04 | ⬜ |
| [SH-08](./SH-08.md) | 依赖解析引擎 | SH-01（可与 SH-05/SH-06 并行） | ⬜ |
| [SH-09](./SH-09.md) | 依赖/marketplace API + 下载统计 | SH-05、SH-08 | ⬜ |

> **说明**: SH-08 仅依赖 Phase 1 骨架（SH-01），可与 **SH-05、SH-06** 并行开发；**SH-09** 需在 SH-05（持久化与 API 形态）与 SH-08（解析结果结构）就绪后集成。**SH-07** 依赖 SH-04（Keycloak / 健康检查基线），宜与 SH-05/SH-06 并行，在合并前统一公开/保护路由清单。

## 阶段完成定义（Definition of Done）

- [ ] Skill 创建、版本发布（tar.gz + skill.json）、详情与元数据更新等端点按 SH-05 验收项全部实现并通过测试
- [ ] 列表检索支持 FTS、标签过滤、排序与分页；包上传/下载走 MinIO，下载端点返回 presigned URL 并更新计数（SH-06）
- [ ] JWT 中间件、JWKS 缓存、四角色 RBAC、公开/保护端点划分与 401/403 响应符合 SH-07
- [ ] `DependencyResolver` 满足 semver 约束、环检测、冲突检测、optionalDependencies 约定；单测覆盖 ≥20 条场景（SH-08）
- [ ] `POST /resolve`、`deps`/`rdeps`、`marketplace.json`、下载日志与 Redis 排行榜按 SH-09 实现并通过测试
- [ ] **本 Phase 内所有新增/变更的 HTTP API 均有对应自动化测试**（含成功路径与主要失败路径）

## 风险与注意事项

- **异步事务边界**：Skill + Version + dependencies 写入须在同一 DB 事务内提交，避免半成功状态。
- **FTS 与中文**：与 Phase 1 一致，优先保证 schema + GIN + 英文/简单分词；中文质量可在后续迭代增强。
- **JWKS 可用性**：须处理 Keycloak 短暂不可用场景（缓存命中、降级错误信息），避免无界重试。
- **marketplace.json**：须与 Anthropic / Claude Code 期望字段对齐，变更时同步失效 Redis 缓存。
