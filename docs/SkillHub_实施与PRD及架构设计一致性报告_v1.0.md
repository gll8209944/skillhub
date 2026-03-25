# SkillHub — 实施与 PRD / 系统架构设计一致性报告

| 字段 | 内容 |
|------|------|
| **文档类型** | 实施一致性 / 设计基线对照（跨版本汇总） |
| **版本** | v1.0 |
| **日期** | 2026-03-24 |
| **对照基线** | `PRD_SkillHub_v1.0.md`、`PRD_SkillHub_v1.1.md`、`系统架构设计_SkillHub_v1.0.md`、`系统架构设计_SkillHub_v1.1.md` |
| **实现与任务证据** | `execution-plans/skillhub-mvp/Task-Board.md`、`docs/W5/W5_实现与文档一致性检查报告_v1.0.md`、本仓库 `src/` 与 `web/` 代码 |

---

## 1. 目的与范围

本报告回答两个问题：

1. 上述四份需求与架构文档中，**在已承诺交付范围内**的内容是否已在当前仓库中落实。
2. 文档中**明确划出的未来阶段 / 非目标 / 延后项**，是否与「未实现」状态一致（避免误判为缺口）。

本报告**不替代**任务包级 DOC-IAR / DOC-ICR；W5 增量仍以 `docs/W5/W5_实现与文档一致性检查报告_v1.0.md` 为逐包依据。

---

## 2. 结论摘要

| 判定对象 | 结论 |
|----------|------|
| **PRD v1.0 §7.1 Phase 1 MVP + 执行计划 W1～W4（SH-01～SH-18）** | 与 `Task-Board.md` 一致，任务状态均为 **DONE**；与架构 v1.0 子系统划分一致。 |
| **PRD v1.1 In-Scope + 架构 v1.1 增量（SH-19～SH-25）** | 与 `Task-Board.md` 一致，均为 **Done**；W5 DOC-ICR 对各包给出 **通过** 结论。 |
| **PRD / 架构全文（含 Phase 2/3/4、Out of Scope、§13 延后项）** | **未要求在本阶段实现**；当前未实现与文档边界 **一致**，不构成交付违约。 |

**一句话**：在 **「Phase 1 MVP + PRD v1.1 承诺增量」** 语义下，可认定 **实施与文档一致、闭环完成**；若将 **全文愿景** 均视为当期交付，则 **不完整**（因文档自身已排除）。

---

## 3. 版本与文档关系

| 文档 | 角色 |
|------|------|
| PRD v1.0 + 系统架构设计 v1.0 | Phase 1 MVP 产品与技术基线 |
| PRD v1.1 + 系统架构设计 v1.1 | 在 v1.0 上的增量整改（统计趋势、`owner=me`、DOC-ICR Gate、前端分块、CLI E2E、`download_logs` HTTP、RBAC E2E 等） |

架构 v1.1 将 **SS-QA** 定义为质量门禁职责（工作流、脚本、模板），**非**独立业务进程，与仓库中 GitHub Actions、`tools/check_doc_icr.py` 等实现方式一致。

---

## 4. 已纳入当期范围且已对齐的实现要点

### 4.1 PRD v1.0 — Phase 1 MVP（§7.1）

与任务板 W1～W4 对应关系保持不变，包括但不限于：

- 后端：Skill CRUD、版本、搜索、下载与统计记录、JWT/RBAC、marketplace 聚合、依赖解析与查询。
- CLI：`install` / `publish` / `search` 等核心命令、Cursor + Claude Code 双格式、依赖级联。
- Web：Marketplace、详情与依赖图、统计与 OIDC 登录。
- 基础设施：Docker Compose（PostgreSQL、Redis、MinIO、Keycloak 等）。
- 包规范：`skill.json` + `SKILL.md` 及依赖字段。

### 4.2 PRD v1.1 — 七条增量需求

| PRD ID | 摘要 | 实现侧锚点（示例） |
|--------|------|-------------------|
| PRD-1.1-001 | 下载趋势 API | `GET /api/v1/stats/trends`，`skillhub/src/skillhub/api/v1/stats.py` |
| PRD-1.1-002 | `owner=me` + 个人仪表盘 | `GET /api/v1/skills?owner=me`，Web `MySkills` 等 |
| PRD-1.1-003 | DOC-ICR + Gate 7 | `docs/templates/DOC-ICR_模板_v1.0.md`，`tools/check_doc_icr.py` |
| PRD-1.1-004 | 前端 Code Splitting | `skillhub/web` 懒加载与 Vite `manualChunks`（见 SH-22 IAR/TVS） |
| PRD-1.1-005 | CLI E2E 管道 | `.github/workflows/cli-e2e.yml`，`skillhub/scripts/e2e/run.sh` |
| PRD-1.1-006 | `download_logs` HTTP 写入口 | `POST /api/v1/download-logs`（内部受控） |
| PRD-1.1-007 | RBAC 越权 E2E | `skillhub/tests/integration/test_rbac_e2e.py`，`.github/workflows/skillhub-rbac-e2e.yml` |

详细测试与偏差说明见 `docs/W5/W5_实现与文档一致性检查报告_v1.0.md` 各 SH-19～SH-25 章节。

---

## 5. 文档明确排除或延后项（不应计为当期缺口）

### 5.1 PRD v1.0

- **§7.2 Phase 2**：评论评分、用户主页、排行榜、标签/分类后台等 — **未实现，符合范围**。
- **§7.3 Phase 3**：多组织/多团队、发布审批、完整 RBAC 管理界面、审计日志扩展等 — **未实现，符合范围**。
- **§7.4 Phase 4**：Skill CI、AI 推荐、Webhook、Git 自动导入等 — **未实现，符合范围**。
- **§7.5 Out of Scope**：Web IDE、非 Markdown 可执行组件、多 Agent 平台、计费、移动 App、完整 i18n 等 — **未实现，符合范围**。
- 文中标注 **Phase 2** 的增强能力（如部分数据模型字段、OpenTelemetry、lock file、Git 导入、Skillset 等）— **路线图，非 MVP 验收项**。

### 5.2 PRD v1.1

- **§8.2 Out of Scope**：评论/推荐、多组织、OLAP 级统计重构、全功能 RBAC 后台、全量审计平台等。
- **§13 决策闭环**：例如 **`GET /api/v1/stats/distribution` 不纳入 v1.1**；个人仪表盘不强制摘要卡片；RBAC E2E 先 Nightly/Release 而非必然每 PR 等。

上述条目 **当前未交付与文档决策一致**。

---

## 6. 已知偏差、风险与建议（非阻塞项）

| 项 | 说明 | 建议 |
|----|------|------|
| W5 ICR（SH-22）曾述 Marketplace「Mock 列表」风险 | 当前 `skillhub/web/src/pages/Marketplace.tsx` 已使用 `useSkillList` 对接列表 API；**文档表述可能滞后于代码** | 在下次 ICR 刷新时删除或改写该偏差段，避免误导审计 |
| NFR 性能指标（P95、搜索时延等） | PRD/架构写的是**目标值**；是否达标依赖压测与生产监控 | 上线前或 major 发布前补充性能测试证据，并可选增订「性能验证报告」 |
| PRD v1.0 中的计划发布日 | 与「代码是否完成」为不同维度 | 以任务板与发版记录为准做里程碑核对 |

---

## 7. 追溯与维护

- **任务级一致性**：继续以各 Sprint/任务包下 DOC-IAR、DOC-ICR、DOC-TVS 为准。
- **本报告升版触发条件**：  
  - PRD / 系统架构设计发布 v1.2 或更大范围修订；  
  - Phase 2 起正式纳入交付范围；  
  - 重大架构变更（例如拆分微服务、更换认证方案）。

---

## 8. 签署与状态

| 角色 | 说明 |
|------|------|
| **结论** | SkillHub **Phase 1 MVP + PRD v1.1 当期范围** 与四份基线文档 **一致**；全文愿景中的未来阶段 **按文档未纳入当期**，不视为实施缺口。 |
| **本版状态** | 基于仓库静态证据与既有 W5 ICR 汇总，**供内部设计一致性存档**。 |

---

*本报告由开发助手根据仓库文件对照整理；正式评审可追加人工签字与日期。*
