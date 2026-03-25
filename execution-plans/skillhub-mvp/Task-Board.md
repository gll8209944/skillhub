# SkillHub MVP — Task Board

> 最后更新: 2026-03-23 (W1~W5 ✅ 全部完成，含 SH-25 RBAC E2E)

## Sprint W1: 基础设施与脚手架

| 任务包 | 标题 | 状态 | 子系统 | 依赖 |
|:------:|------|:----:|--------|------|
| SH-01 | Monorepo 项目骨架 | ✅ DONE | SS-API, SS-CLI, SS-PKG, SS-DEP | — |
| SH-02 | Docker Compose 基础设施 | ✅ DONE | SS-INFRA | SH-01 |
| SH-03 | 数据模型与 Alembic 迁移 | ✅ DONE | SS-API, SS-INFRA | SH-02 |
| SH-04 | Keycloak Realm 配置 + 健康检查 | ✅ DONE | SS-AUTH, SS-API | SH-02 |

## Sprint W2: 后端 API 与依赖引擎

| 任务包 | 标题 | 状态 | 子系统 | 依赖 |
|:------:|------|:----:|--------|------|
| SH-05 | Skill CRUD + 版本管理 API | ✅ DONE | SS-API, SS-PKG, SS-INFRA | SH-03 |
| SH-06 | MinIO 存储 + 全文搜索 | ✅ DONE | SS-API, SS-INFRA | SH-03 |
| SH-07 | JWT 认证中间件 + RBAC | ✅ DONE | SS-AUTH, SS-API | SH-04 |
| SH-08 | 依赖解析引擎 | ✅ DONE | SS-DEP | SH-01 |
| SH-09 | 依赖/marketplace API + 下载统计 | ✅ DONE | SS-API, SS-DEP, SS-INFRA | SH-05, SH-08 |

## Sprint W3: CLI 核心命令

| 任务包 | 标题 | 状态 | 子系统 | 依赖 |
|:------:|------|:----:|--------|------|
| SH-10 | CLI 骨架 + login 命令 | ✅ DONE | SS-CLI, SS-AUTH | SH-07 |
| SH-11 | publish + init 命令 | ✅ DONE | SS-CLI, SS-PKG, SS-API | SH-05, SH-10 |
| SH-12 | install 命令（级联依赖 + 双格式） | ✅ DONE | SS-CLI, SS-PKG, SS-DEP, SS-API | SH-09, SH-10 |
| SH-13 | search + info + list + deps 命令 | ✅ DONE | SS-CLI, SS-DEP | SH-06, SH-10 |
| SH-14 | update + uninstall + outdated + check | ✅ DONE | SS-CLI, SS-DEP | SH-12 |

## Sprint W4: Web 前端与集成

| 任务包 | 标题 | 状态 | 子系统 | 依赖 |
|:------:|------|:----:|--------|------|
| SH-15 | Marketplace 首页 + OIDC 登录 | ✅ DONE | SS-WEB, SS-AUTH | SH-07 |
| SH-16 | Skill 详情页 + 依赖关系图 | ✅ DONE | SS-WEB, SS-API | SH-09 |
| SH-17 | 统计面板 + Claude Code 原生集成 | ✅ DONE | SS-WEB, SS-API | SH-09 |
| SH-18 | 端到端验证 + 项目文档 | ✅ DONE | ALL | SH-14, SH-17 |

## Sprint W5: v1.1 增量整改

| 任务包 | 标题 | 状态 | 子系统 | 依赖 | 里程碑 |
|:------:|------|:----:|--------|------|:------:|
| SH-19 | 下载趋势 API + 统计页真实数据接入 | ✅ Done | SS-API, SS-WEB, SS-INFRA | SH-09 | M1 |
| SH-20 | owner=me 查询 + 个人仪表盘 | ✅ Done | SS-API, SS-WEB, SS-AUTH | SH-07, SH-15 | M1 |
| SH-21 | download_logs 内部受控 HTTP API | ✅ Done | SS-API, SS-INFRA, SS-AUTH | SH-09 | M4 |
| SH-22 | 前端 Code Splitting 与性能优化 | ✅ Done | SS-WEB | SH-15, SH-17 | M3 |
| SH-23 | DOC-ICR 强制化与 Gate 7 校验 | ✅ Done | SS-QA | — | M2 |
| SH-24 | CLI E2E 自动化测试管道 | ✅ Done | SS-QA, SS-CLI, SS-INFRA, SS-API | SH-10~SH-14 | M3 |
| SH-25 | RBAC 越权 E2E 安全测试 | ✅ Done | SS-QA, SS-AUTH, SS-API | SH-07 | M2 |

**SH-25 交付说明**：已实现。集成用例见 `skillhub/tests/integration/test_rbac_e2e.py`；GitHub Actions 工作流见 `.github/workflows/skillhub-rbac-e2e.yml`（cron Nightly、`skillhub-v*` 标签推送、`workflow_dispatch` 手动触发；跑前会执行该文件后接全量 `pytest -q`）。

## 状态说明

- ⬜ TODO — 未开始
- 🔵 IN PROGRESS — 进行中
- ✅ DONE — 已完成
- ⏸️ BLOCKED — 阻塞中
