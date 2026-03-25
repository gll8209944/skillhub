# SkillHub — 测试方案 v1.0

> **项目**：SkillHub（Skill 注册中心 / CLI / Web Marketplace）  
> **版本**：v1.0（初稿）  
> **日期**：2026-03-24  
> **基线文档**：`docs/se/Master_RTM.json`、`docs/PRD_SkillHub_v1.1.md`、`docs/se/DR_Subsystem_Map.md`  
> **适用范围**：Python FastAPI、Click CLI、React Web、pytest、GitHub Actions  
> **姊妹文档**（同仓库另一产品线）：AMR 开发平台测试方案见 [`../测试方案_AMR开发平台_v1.0.md`](../测试方案_AMR开发平台_v1.0.md)

---

## 1. 测试目标

| 目标 | 说明 |
|------|------|
| DR 可追溯 | 每条 DR/NFR 至少有一种验证手段（UT / IT / E2E / 演示 / 检查），自动化部分可追溯到具体测试文件 |
| 子系统闭环 | SS-API、SS-CLI、SS-PKG、SS-DEP、SS-AUTH、SS-INFRA、SS-QA 有明确测试分层；SS-WEB 补齐自动化 |
| 回归可重复 | CLI 真栈 E2E、RBAC 越权场景可在 CI 或定时任务中重复执行 |
| 门禁诚实 | CI 中执行的步骤与文档声明一致；覆盖率报告若启用则需有阈值策略（可选阶段启用） |

---

## 2. 测试范围与子系统映射

### 2.1 子系统清单（8 个子系统 + SS-QA）

| 编码 | 子系统 | 技术栈 | 当前自动化测试状态 |
|------|--------|--------|-------------------|
| SS-API | 后端 API | FastAPI + SQLAlchemy | 多文件 UT/IT，覆盖 Skill/搜索/解析/统计/RBAC 相关 API |
| SS-CLI | CLI | Click + Rich | UT/IT 最完整；真栈 E2E 单文件 |
| SS-WEB | Web 前端 | React 19 + Vite + Ant Design | **当前无 Vitest/Playwright 自动化** |
| SS-PKG | 包格式 | tar.gz、skill.json | UT（校验、打包管线） |
| SS-DEP | 依赖解析 | DAG + semver | UT 密集（`test_dep.py` 等） |
| SS-AUTH | 认证授权 | Keycloak + JWT | UT + `test_rbac_e2e.py` |
| SS-INFRA | 基础设施 | PG / MinIO / Redis / Compose | UT/IT 分散；E2E 依赖 Compose 栈 |
| SS-QA | 质量门禁 | pytest、流水线 | DOC-ICR Gate UT；E2E/RBAC 编排依赖 Actions |

### 2.2 代码资产规模（pytest / 仓库内可执行）

| 区域 | 路径 | 约略规模 |
|------|------|---------|
| 后端与共享测试 | `skillhub/tests/unit`、`skillhub/tests/integration`、`skillhub/tests/e2e` | 多文件，含 IT/E2E |
| CLI 包测试 | `skillhub/cli/tests` | 多文件 UT/IT |
| **合计** | — | **约 44 个测试源文件、约 290 条 `pytest` 用例**（以本地 `pytest --collect-only` 为准） |

---

## 3. 测试分层策略

```
                    ┌────────────────────────┐
                    │  E2E：真栈 CLI + Compose  │  ← `tests/e2e/test_cli_real_stack.py`
                    │  + RBAC 越权矩阵（HTTP）   │  ← `tests/integration/test_rbac_e2e.py`
                    ├────────────────────────┤
                    │  集成测试：TestClient / 真实 DB │  ← `tests/integration/test_*_api.py`
                    ├────────────────────────┤
                    │  单元测试：服务/解析/CLI 逻辑   │  ← `tests/unit/*`、`cli/tests/*`
                    └────────────────────────┘
```

| 测试层级 | 框架 | 触发建议 | 说明 |
|---------|------|---------|------|
| UT | pytest | 每次 PR / 本地 pre-push | 默认 `SKILLHUB_CLI_E2E` 未设时 E2E 可跳过 |
| IT | pytest + httpx AsyncClient 等 | 每次 PR | 需 DB/Redis 等可由 CI 服务或容器提供 |
| E2E（CLI 真栈） | pytest + `scripts/e2e/run.sh` | skillhub 路径变更、定时、手动 | 当前 workflow：`cli-e2e.yml` |
| E2E（全量 pytest） | `pytest` 全仓库 tests | 定时、tag、手动 | 当前 workflow：`skillhub-rbac-e2e.yml` |

---

## 4. 测试与需求（DR/NFR）关联矩阵

### 4.1 按 DR：自动化覆盖摘要

| DR / NFR | 标题 | 自动化 | 主要测试资产 | 覆盖度 |
|----------|------|--------|-------------|--------|
| US-101 | 发布 Skill | ✅ | `test_skill_*`、`test_publish_*`、`test_cli_init_publish`、`test_cli_real_stack` | 高 |
| US-102 | 发布新版本 | ✅ | 同上 | 高 |
| US-103 | 包格式规范 | ✅ | `test_upload_validator`、`test_pkg`、`test_manifest`、`test_packager` | 高 |
| US-201 | 全文搜索 | ✅ | `test_search_api`、`test_cache`、`test_search_client`、`test_cli_real_stack` | 高 |
| US-202 | 浏览市场 | ⚠️ | API 列表/分页 IT；**无 Web UI 测试** | 中 |
| US-203 | 查看详情 | ✅ | `test_skill_service`、`test_info_client`、`test_cli_real_stack` | 高 |
| US-301 | 安装到 Cursor | ✅ | `test_cli_install`、`test_artifact_fetcher`、`test_cli_real_stack` | 高 |
| US-302 | 安装到 Claude Code | ⚠️ | `test_cli_install`、`test_agent_layout` | 中 |
| US-303 | Agent 自动检测 | ⚠️ | `test_agent_layout`（UT） | 中 |
| US-304~307 | 更新/列出/卸载/outdated | ✅ | `test_lifecycle_logic`、`test_cli_lifecycle` | 高 |
| US-351~355 | 依赖声明/安装/树/卸载/冲突 | ✅ | `test_dep`、`test_resolve_*`、`test_deps_logic`、`test_cli_*` | 高 |
| US-501 | marketplace.json | ⚠️ | `test_marketplace_service`、`test_resolve_api` | 中 |
| US-502 | Claude Code 原生安装 | ⚠️ | 路径与基本安装；**原生 /plugin 链弱** | 低 |
| US-601 | CLI 登录 | ✅ | `cli/tests/test_*auth*`、`test_cli_integration`、`test_cli_real_stack` | 高 |
| **US-602** | **Web 登录** | ❌ | **无前端测试** | **无** |
| US-603 | RBAC | ✅ | `test_auth`、`test_rbac_e2e` | 高 |
| US-701~702 | 下载记录与统计 | ✅ | `test_stats_service`、`test_resolve_api` | 中~高 |
| US-702A | 下载趋势 | ✅ | `test_stats_service`、`test_resolve_api` | 高 |
| US-702B | 我的 Skill | ✅ | `test_skill_api`（owner=me） | 高 |
| US-701A | 下载写入入口 | ⚠️ | 主要在 `test_rbac_e2e` 中间接覆盖 | 中 |
| NFR-ICR-001 | DOC-ICR | ✅ | `test_doc_icr_gate` | 高 |
| **NFR-PERF-001** | **前端懒加载** | ❌ | **无 Web 测试 / bundle 门禁** | **无** |
| NFR-TEST-001 | CLI 真栈 E2E | ✅ | `test_cli_real_stack`、`scripts/e2e/run.sh` | 高（CI 子集见第 5 节） |
| NFR-SEC-001 | RBAC 越权 E2E | ✅ | `test_rbac_e2e` | 高 |

### 4.2 按子系统：测试文件归属（摘要）

| 子系统 | 典型测试文件 | 说明 |
|--------|-------------|------|
| SS-API | `test_skill_api.py`、`test_search_api.py`、`test_resolve_api.py`、`test_skill_service.py` | IT 为主，辅以 UT |
| SS-CLI | `cli/tests/test_cli_*.py` | 命令与用例编排最完整 |
| SS-PKG | `test_upload_validator.py`、`test_pkg.py`、`test_packager.py`、`test_manifest.py` | 与 US-103 强相关 |
| SS-DEP | `test_dep.py`、`test_resolve_service.py` | 算法与冲突场景 |
| SS-AUTH | `test_auth.py`、`test_keycloak_auth.py`、`test_rbac_e2e.py` | 含越权矩阵 |
| SS-INFRA | `test_storage.py`、`test_cache.py`、`test_health.py` | 存储/缓存/健康 |
| SS-QA | `test_doc_icr_gate.py` | 文档门禁 UT |
| SS-WEB | — | **待补：Vitest + 可选 Playwright** |

---

## 5. CI 质量门禁现状与改进

### 5.1 与工作流对应关系

| Workflow | 触发 | 实际覆盖 |
|----------|------|---------|
| 根目录 `ci.yml` | AMR 主仓 push/PR | **不执行** SkillHub pytest（除非后续显式增加 job） |
| `cli-e2e.yml` | `skillhub/**` 变更等 | 真栈 + **`tests/e2e/test_cli_real_stack.py`（子集）** |
| `skillhub-rbac-e2e.yml` | 定时 / 手动 / tag | `test_rbac_e2e.py` + **全量 `pytest`**（含 coverage 报告，默认无失败阈值） |

### 5.2 已知差距

| 问题 | 影响 |
|------|------|
| 主仓 `ci.yml` 未跑 SkillHub | 仅改其他目录的 PR 不会触发 SkillHub 测试 |
| PR 级可能只跑 CLI E2E 单文件 | 与「全量 290 条」门禁不一致 |
| SS-WEB 无自动化 | US-602、NFR-PERF-001 无法在 CI 证明 |
| 覆盖率无 `fail-under` | 覆盖率下降不会导致 CI 失败 |

### 5.3 改进建议（可与 AMR 方案分阶段并行）

| 阶段 | 动作 |
|------|------|
| Phase 1 | 在根 `ci.yml` 增加 `skillhub` job：`uv sync` + `pytest tests/ cli/tests`（E2E 用 marker 跳过或单独 job） |
| Phase 2 | `skillhub/web` 引入 Vitest；至少覆盖登录回调与关键页面；NFR-PERF 可用 build 分析或 Lighthouse CI |
| Phase 3 | `pyproject.toml` 增加 `--cov-fail-under`（分模块逐步提高） |
| Phase 4 | 可选：Playwright 对 Marketplace 关键路径 3~5 条 |

---

## 6. 回归测试方案

### 6.1 触发矩阵

| 变更类型 | 回归范围 | 命令/工作流 |
|---------|---------|------------|
| 仅 SS-CLI | CLI UT/IT + CLI E2E | `pytest cli/tests` + `SKILLHUB_CLI_E2E=1` 跑 e2e |
| SS-API 合同或路由 | IT 全量 + RBAC | `pytest tests/integration` + `test_rbac_e2e.py` |
| SS-DEP / skill.json  schema | `test_dep` + `test_upload_validator` + 发布链 IT | 定向子集 + 全量 |
| SS-AUTH / Keycloak  realm | `test_auth` + `test_rbac_e2e` + CLI 登录 IT | 必跑 |
| 发布前 | 全量 pytest + CLI 真栈 E2E | `skillhub-rbac-e2e.yml` 等价本地命令 |

### 6.2 与 RTM 验证方式对齐

`Master_RTM.json` 中 `rtm_rows` 的 `verification_method`（test / demonstration / inspection / build）需在测试方案中落地：

- **test**：以 pytest 为主，优先 UT+IT+E2E。
- **demonstration**：Web 侧目前缺自动化时，保留**联调记录 / 手工脚本**作为证据，并规划 Vitest/Playwright。
- **inspection / build**：DOC-ICR、前端构建体积等走门禁脚本或 CI 步骤，与 NFR 条目对应。

---

## 7. 测试补全优先级

| 优先级 | 编号 | 缺口 | 建议 |
|--------|------|------|------|
| P0 | SH-GAP-01 | US-602、SS-WEB 零测试 | 增加 `skillhub/web` 单元测试 + 登录/OIDC mock |
| P0 | SH-GAP-02 | 主 CI 不跑 SkillHub | 根 `ci.yml` 增加 SkillHub job |
| P1 | SH-GAP-03 | NFR-PERF-001 | 构建时分 chunk 检查或包体积预算 |
| P1 | SH-GAP-04 | US-502 覆盖弱 | 增加与 marketplace 安装路径相关的 IT 或文档化手工用例 |
| P2 | SH-GAP-05 | 覆盖率阈值 | `cov-fail-under` 分阶段上调 |

---

## 8. 验收标准（SkillHub）

| 维度 | 验收条件 |
|------|---------|
| DR 自动化 | 除明确为「演示/检查」且已备案的 DR 外，P0 DR 均有 pytest 可追溯用例 |
| SS-WEB | v1.1 后一版内补齐 US-602 相关自动化（至少 UT + 1 条 IT 或 E2E） |
| CI | 默认 PR 路径下 SkillHub 变更必跑 UT+IT；E2E 策略与文档一致 |
| RBAC | `test_rbac_e2e` 场景与 `NFR-SEC-001` 矩阵保持同步更新 |

---

## 附录 A：测试路径清单（速查）

| 路径 | 内容 |
|------|------|
| `skillhub/tests/unit/` | 服务、模型、依赖、鉴权、ICR Gate 等 UT |
| `skillhub/tests/integration/` | `test_skill_api`、`test_search_api`、`test_resolve_api`、`test_rbac_e2e` |
| `skillhub/tests/e2e/` | `test_cli_real_stack.py`（真栈 CLI） |
| `skillhub/cli/tests/` | CLI 命令、安装、生命周期、认证等 |
| `skillhub/scripts/e2e/run.sh` | 本地/CI 真栈编排入口 |
| `.github/workflows/cli-e2e.yml` | CLI E2E |
| `.github/workflows/skillhub-rbac-e2e.yml` | RBAC + 全量 pytest |

---

## 附录 B：变更记录

| 日期 | 版本 | 说明 |
|------|------|------|
| 2026-03-24 | v1.0 | 初稿：与 `Master_RTM.json` v1.1、DR 子系统映射及当前 pytest 资产对齐 |
