# SkillHub MVP 执行计划

> **项目**: SkillHub — AI Agent Skill 注册中心与依赖管理平台
> **版本**: v1.1
> **时间跨度**: 5 Sprints（每 Sprint 1 周）
> **总任务包**: 25 个（SH-01 ~ SH-25）
> **追溯基线**: `docs/skillhub/se/Master_RTM.json` (25+7 DR/NFR / 7 SS / 12 IR)

## 项目概述

SkillHub 为 Cursor 和 Claude Code 用户提供统一的 Skill 注册、发现、安装和依赖管理服务。MVP 覆盖：

- **注册中心**: Skill 发布、版本管理、全文搜索
- **依赖引擎**: DAG 拓扑排序、semver 匹配、冲突检测
- **CLI 工具**: install / publish / search / login 等 12 条命令
- **Web 市场**: Marketplace 首页、详情页、OIDC 登录、统计面板

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | FastAPI 0.115+ / SQLAlchemy 2.0 / Pydantic 2.0 / Uvicorn |
| CLI | Click 8.1 / Rich 13.0 / httpx 0.27 / keyring 25.0 |
| 前端 | React 19 / Ant Design 5 / Vite 6 / TypeScript 5.5 |
| 依赖引擎 | Python graphlib / python-semver |
| 数据库 | PostgreSQL 16 (tsvector+GIN FTS) |
| 缓存 | Redis 7-alpine |
| 对象存储 | MinIO RELEASE.2024-11 |
| 认证 | Keycloak 24.0 (OIDC + Device Auth Grant) |

## Phase 结构

| Phase | Sprint | 名称 | 任务包 | 关键产出 |
|:-----:|:------:|------|:------:|---------|
| 1 | W1 | 基础设施与脚手架 | SH-01 ~ SH-04 | 项目骨架 + Docker 环境 + 数据模型 + Keycloak |
| 2 | W2 | 后端 API 与依赖引擎 | SH-05 ~ SH-09 | Skill CRUD + 搜索 + 认证 + 依赖解析 + marketplace |
| 3 | W3 | CLI 核心命令 | SH-10 ~ SH-14 | 12 条 CLI 命令 + 双格式安装器 |
| 4 | W4 | Web 前端与集成 | SH-15 ~ SH-18 | Marketplace + 详情页 + 统计面板 + E2E 验证 |
| 5 | W5 | v1.1 增量整改 | SH-19 ~ SH-25 | 趋势 API + owner=me + Code Splitting + DOC-ICR + CLI/RBAC E2E |

## DR 覆盖统计

- 25 条 MVP DR 全部分配到至少 1 个任务包（Phase 1-4 覆盖）
- v1.1 新增 7 条 DR/NFR 全部分配到 Phase 5（SH-19 ~ SH-25）
- 详见 `Feature-Traceability.md`

## 状态总览

| Phase | 状态 | 进度 |
|:-----:|------|------|
| 1 | ⬜ 未开始 | 0/4 |
| 2 | ⬜ 未开始 | 0/5 |
| 3 | ⬜ 未开始 | 0/5 |
| 4 | ⬜ 未开始 | 0/4 |
| 5 | ⬜ 未开始 | 0/7 |

## 并行策略

- Phase 1 全部串行（环境依赖前置）
- Phase 2 中 SH-08（依赖引擎）可与 SH-05/SH-06 并行
- Phase 3 中 SH-10 完成后，SH-11 ~ SH-14 可部分并行
- Phase 4 中 SH-15/SH-16 可与 SH-17 并行
- Phase 5 中 SH-22/SH-23 独立可并行；SH-24/SH-25 串行

## 风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| Python 3.9 环境（当前）不满足 3.11+ 要求 | 阻塞 | P0 阶段升级 Python 或使用 Docker |
| Keycloak Device Auth Grant 配置复杂 | W1 延期 | 准备 realm-export.json 自动导入 |
| PostgreSQL FTS 中文支持有限 | 搜索质量 | 先用 unaccent + 空格分词，后续可加 pg_jieba |
| FastAPI 维护者变动 | 长期 | 紧跟 0.115 稳定版，保持 Starlette 兼容 |
