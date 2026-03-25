# SkillHub 全量实施评审：代码库 vs PRD / 系统架构 / 质量基线

## Full Implementation Review — SkillHub

| 字段 | 内容 |
|------|------|
| **文档类型** | 全量实施评审（覆盖子系统、数据、安全、CLI、测试与交付物；**不局限于**前后端 HTTP 契约） |
| **版本** | v1.0 |
| **评审日期** | 2026-03-24 |
| **代码基线** | 仓库 `skillhub/`（API + Web + CLI）、`.github/workflows` 中 SkillHub 相关工作流 |
| **文档基线** | `PRD_SkillHub_v1.0.md`、`PRD_SkillHub_v1.1.md`、`系统架构设计_SkillHub_v1.0.md`、`系统架构设计_SkillHub_v1.1.md` |
| **交叉引用** | `docs/实现评审_SkillHub_实施与文档一致性_前后端数据对接_v1.0.md`（接口专项）；`docs/W5/W5_实现与文档一致性检查报告_v1.0.md`（v1.1 整改任务包 DOC-ICR） |

---

## 1. 评审方法与证据来源

1. **静态对照**：PRD / 系统架构中的子系统划分、NFR、v1.1 七项整改与仓库目录、模块职责对照。
2. **代码走查**：`skillhub/src/skillhub/`（API、Service、ORM、auth、dep、pkg、storage、cache）、`skillhub/web/`、`skillhub/cli/`。
3. **测试与流水线**：`skillhub/tests/`（unit / integration / e2e）、`skillhub/tests/integration/test_rbac_e2e.py`、`.github/workflows/cli-e2e.yml`、`.github/workflows/skillhub-rbac-e2e.yml`。
4. **交付物链**：W5 DOC-ICR 汇总与各 SH-xx IAR/TVS 结论（作为「已声称通过」的基线；**本评审独立判断**与 PRD/架构的一致性）。

**说明**：本文件中的测试计数、构建体积等**数字**部分引用 W5 DOC-ICR 与 CHANGELOG 中的记录；在发布或里程碑冻结前，应以当前分支上**实际执行的** `pytest` / `pnpm build` / CI 日志为准再次核对（符合「先执行、后写文档」原则）。

---

## 2. 总评

| 维度 | 评分（1–5） | 一句话 |
|------|------------|--------|
| 架构分层与模块化 | 4 | FastAPI 分层清晰；依赖解析（`dep/`）、包校验（`pkg/`）、存储与缓存边界明确 |
| PRD v1.0 功能覆盖 | 3–4 | 核心 CRUD、搜索、marketplace、依赖解析、下载与 CLI 主链路齐备；PRD API 表部分路径与实现不一致 |
| PRD v1.1 整改闭环 | 3–4 | 趋势、`owner=me`、DOC-ICR Gate、Code Splitting、RBAC/CLI E2E 管道与 W5 文档有证据；**统计权限语义**与 **内部写入口模型** 与高层 PRD/架构仍有张力 |
| 安全与 RBAC | 4 | 下载与写操作有角色依赖；集成级 RBAC E2E 存在；**趋势接口**与架构矩阵、PRD §9.1「统计与 RBAC 对齐」需统一口径 |
| 数据与可观测 | 4 | `users`、`author_id`、`download_logs`、TSVECTOR 搜索、请求 ID 中间件；`download_logs` 的 `agent_type` 等在 API 层暴露不完整导致前端难以全真实展示 |
| 文档与契约一致性 | 3 | v1.0 PRD 端点表、v1.1 架构示例 JSON 与运行代码存在漂移；W5 ICR 中个别偏差说明（如首页 Mock）可能已随代码演进过时 |

---

## 3. 子系统视角（对照架构 v1.0 / v1.1）

### 3.1 SS-API（后端 API）

- **符合点**：模块化路由（skills / versions / stats / marketplace / resolve / health / public_config）；统一错误处理与业务异常映射；Pydantic DTO 与 OpenAPI 友好。
- **关注点**：
  - **路径契约**：`POST /api/v1/resolve` 与 PRD v1.0 表 `POST /api/v1/skills/resolve` 不一致；依赖树、反向依赖路径为 `/skills/{name}/deps`、`/rdeps`，与 v1.0 表中「versions 子路径」表述不同。**CLI 已与实现一致**（`ResolveClient` → `/api/v1/resolve`）。
  - **统计**：`GET /stats/top` 当前可无认证访问（与「统计类接口是否一律登录」的产品策略需对齐）。
  - **趋势**：实现为**全库按日聚合**；与 PRD v1.1 §9.1「统计类 API 需与 RBAC 对齐」、架构 v1.1 权限矩阵存在**语义差距**（详见接口专项评审 §Must-fix）。

### 3.2 SS-DEP（依赖解析引擎）

- **符合点**：`dep/application`、`dep/domain`、`dep/infrastructure/db_registry` 分层；与 `ResolveService`、CLI `ResolveClient` 配合形成闭环。
- **关注点**：解析结果契约（`install_order`、sha256 等）需在 OpenAPI/开发者文档中单点维护，避免仅散落在 CLI 解析代码中。

### 3.3 SS-PKG（包格式与校验）

- **符合点**：`pkg/application/upload_validator.py`、`skill.json` schema、tar、semver、SHA256 与版本发布链路一致（与 W2/W3 设计方向一致）。
- **关注点**：大文件与存储失败时的用户可见错误信息是否足够（属运维/UX 层，未在本次深测）。

### 3.4 SS-INFRA（PostgreSQL、Redis、MinIO、迁移）

- **符合点**：SQLAlchemy 2.0 模型；Alembic 迁移；`Skill.author_id` 支撑 `owner=me`；`download_logs` 索引支撑趋势聚合；MinIO 适配与启动时 `ensure_buckets` 容错。
- **关注点**：Redis 为可选缓存路径，需在运维文档标明「无 Redis 时的性能与行为」。

### 3.5 SS-AUTH（Keycloak / JWT / RBAC）

- **符合点**：`JWTValidator` + JWKS；`Principal` / `Role`；`require_role`、`require_download_principal`（下载限 DEVELOPER+）；可选匿名浏览列表与详情的设计与 Web 场景匹配。
- **关注点**：**内部写入口**若仅 `require_role(DEVELOPER)`，与架构 v1.1 建议的「专用 internal client + scope」相比偏宽；是否接受需在安全基线中写明。

### 3.6 SS-WEB（React / OIDC）

- **符合点**：OIDC 登录与 `getAccessToken` 注入 API；路由级 `lazy` + `Suspense` + `PageSkeleton`；`vite.config.ts` 对 recharts/framer-motion 的 `manualChunks` 与 `modulePreload` 过滤，符合 NFR-PERF-001 方向；Marketplace 使用 `useSkillList` **走真实列表 API**（W5 SH-22 ICR 中「Mock 列表」偏差说明**可能已过时**，建议升版 ICR 或删除该条）。
- **关注点**：`StatsPanel` 中 **Agent 分布**仍为前端固定比例虚构，与「统计页真实数据」产品表述及架构「真实数据优先」存在**体验与诚信**风险；趋势线本身已接后端。

### 3.7 SS-CLI

- **符合点**：命令结构完整（search/install/publish/deps/login 等）；HTTP 客户端与 API 前缀一致；凭证存储（keyring / 文件）符合 NFR 方向。
- **关注点**：CLI 与 API 路径强耦合——PRD v1.0 若对外承诺 `/skills/resolve`，需改文档或增加兼容别名路由。

### 3.8 SS-QA（v1.1 显式子系统）

- **符合点**：`tools/check_doc_icr.py` + 模板；`test_doc_icr_gate.py`；`cli-e2e.yml`、`skillhub-rbac-e2e.yml`；W5 DOC-ICR 逐包勾选 **SH-19～SH-25**。
- **关注点**：全量回归仍以本仓库 `pytest` 与 CI 为准；Nightly/Release Gate 策略与 PRD DEC-4 一致化需在运维侧确认。

---

## 4. PRD v1.1 七项整改 — 全量核对

| PRD ID | 主题 | 实现与文档证据 | 评审意见 |
|--------|------|----------------|----------|
| PRD-1.1-001 | 趋势 API + Web 真实趋势 | `GET /stats/trends`、`StatsPanel`/`useStatsTrends`；W5 SH-19 | **接口与前端已接**；**权限/数据范围**与 PRD §9.1、架构矩阵不一致风险 → **Must-fix 级产品/安全决策** |
| PRD-1.1-002 | `owner=me` + 个人仪表盘 | `author_id`、`list_skills`、`MySkills.tsx`；W5 SH-20 | **通过** |
| PRD-1.1-003 | DOC-ICR + Gate 7 | 模板、校验脚本、单测；W5 SH-23 | **通过**（持续依赖执行纪律） |
| PRD-1.1-004 | Code splitting / 性能 | `App.tsx` lazy、`vite.config.ts`；W5 SH-22 构建数据 | **通过**；同步更新过时 ICR 偏差描述 |
| PRD-1.1-005 | CLI E2E 管道 | `cli-e2e.yml`、`tests/e2e`、`run.sh`；W5 SH-24 | **通过**（以 CI 日志为真） |
| PRD-1.1-006 | download_logs HTTP | `POST /download-logs`、201/404/422；W5 SH-21 | **功能通过**；**「内部受控」**实现模型与架构 §6.4.1 **部分不一致** → Should-fix |
| PRD-1.1-007 | RBAC 越权 E2E | `test_rbac_e2e.py`、workflow；W5 SH-25 | **通过**；矩阵场景与 DELETE 映射已在 ICR 说明 |

---

## 5. PRD v1.0 / 架构 v1.0 基线 — 非接口类差异摘要

- **能力可能存在缺口或命名漂移**：如 PRD 表 `GET /api/v1/skills/{name}/stats` 与当前「全局 top/trends」并存时，**单 Skill 统计**是否仍需独立端点，需在 PRD 或 OpenAPI 中显式标注「已废弃/由 xx 替代」。
- **ADR 级一致性**：架构 v1.0 中「服务端解析 `/api/v1/skills/resolve`」与实现 `/api/v1/resolve」——属**同一能力、不同 URL**，建议在架构文档升版为「权威路径」表，避免多重真理源。
- **多租户 / Phase 2**：PRD 已声明 Out of Scope；当前数据模型无组织维度——**符合** v1.1 非目标。

---

## 6. 数据模型与审计链

- **skills**：`author_id` 可空、ON DELETE SET NULL，与「用户映射」「我的 Skill」一致。
- **download_logs**：含 `skill_id`、`version`、`user_id`、`agent_type`、`downloaded_at` 等；`record_download` 与主下载链路、HTTP 写入口共用服务层，**符合** PRD「不得两套写入规则」。
- **缺口**：前端 **Agent 分布**未消费 `agent_type` 聚合；若产品要真实分布，需新增只读聚合 API 或砍掉该图。

---

## 7. 安全与合规（扩展）

- **下载**：VIEWER 无下载权，与 PRD 一致。
- **统计**：全库趋势对「仅登录」用户可见的范围是否包含 VIEWER——**当前实现与测试**允许 VIEWER 读趋势；**与架构 v1.1 §8.1 矩阵**冲突，**与 PRD §9.1** 可能冲突。**必须**做单一决策并同步三处：代码、测试、PRD/架构。
- **内部写**：`POST /download-logs` 对任意 DEVELOPER 开放时，需评估滥用面；若坚持架构中的 internal client 方案，应列实施任务与 Keycloak 配置项。

---

## 8. 可维护性与演进

- **优点**：依赖解析与 API 解耦；请求 ID 中间件利于排障；CHANGELOG 对 SH-xx 有条目。
- **建议**：维护**单一 OpenAPI 或「API 权威表」**（可从 FastAPI 导出），使 PRD 附录、架构、CLI、Web 共用；减少「表格式 PRD」与代码手工双写。

---

## 9. 与专项接口评审的关系

前后端 **JSON 字段级**对齐、趋势响应字段名、`days` 上限、PRD v1.0 路径差异等，详见：

`docs/实现评审_SkillHub_实施与文档一致性_前后端数据对接_v1.0.md`

本全量评审**继承**该文档中的 Must-fix / Should-fix，并在此基础上扩展子系统、数据、安全、CLI、QA。

---

## 10. 综合建议决策

1. **立即决策**：统计趋势的数据范围与角色策略（对齐 PRD §9.1 + 架构矩阵 + 当前测试）。
2. **短期**：升版 PRD/架构「权威 API 路径」；修正或删除 W5 ICR 中与当前 Marketplace 实现不符的「Mock 列表」偏差行；处理 StatsPanel 虚构 Agent 图。
3. **中期**：`download-logs` 是否收紧为 internal client / 专用 scope；单 Skill 统计端点是否保留或正式废弃。

---

## 11. 修订记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v1.0 | 2026-03-24 | 初稿：全量实施评审（子系统 + v1.1 整改 + 数据与安全 + CLI/QA） |
