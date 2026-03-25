# SkillHub 实施评审：实现与 PRD/架构一致性（前后端数据对接）

## Implementation Review — SkillHub Code vs PRD & System Architecture

| 字段 | 内容 |
|------|------|
| **文档类型** | 实施评审 / 实现与文档一致性（非 DOC-IAR 任务包审计） |
| **版本** | v1.0 |
| **评审日期** | 2026-03-24 |
| **评审范围** | 本仓库根目录 `docs/` 下 PRD v1.0/v1.1 与系统架构设计 v1.0/v1.1 |
| **关联基线** | `PRD_SkillHub_v1.0.md`、`PRD_SkillHub_v1.1.md`、`系统架构设计_SkillHub_v1.0.md`、`系统架构设计_SkillHub_v1.1.md` |
| **评审结论摘要** | 主链路前后端 JSON 契约基本对齐；趋势权限语义、`scope`/字段命名、`days` 上限、内部写入口模型及部分 PRD API 路径与实现存在偏差；统计页局部仍为前端虚构数据 |

---

## 1. 评审类型与方法

- **类型**：Document Review + Implementation Audit（对照需求/架构文档，核对实际代码与前端调用）。
- **方法**：阅读上述四份基线文档；检索并阅读 `skillhub/src/skillhub/`（FastAPI、Service、Schema）与 `skillhub/web/src/`（`api/client.ts`、`api/types.ts`、关键页面）；对照集成测试 `tests/integration/` 中与 RBAC、趋势、download-logs 相关的用例。

---

## 2. 结论摘要

1. **前后端数据契约**（Skill 列表/详情、分页、`owner=me`、Top、趋势序列、依赖树、marketplace、下载 presigned URL）：**整体对齐**，`web` 与后端 Pydantic/路由在主要路径上可闭环。
2. **与 v1.1 文档/需求的偏差**集中在：**趋势接口的权限与数据范围**、**响应形态（`items`/`scope` vs `trends`）**、**`days` 参数上限**、**内部 `download-logs` 受控模型**；另有 **PRD v1.0 API 表路径与实现路径不一致**（主要影响 CLI/第三方集成）；**统计页 Agent 分布仍为前端按比例虚构**。

---

## 3. 前后端对接 — 已对齐项

| 能力 | 后端 | 前端 | 说明 |
|------|------|------|------|
| Skill 列表 + 分页 + 筛选 | `GET /api/v1/skills` + `PaginatedSkillsResponse` | `fetchSkills` / `PaginatedSkills` | `items/total/page/size/pages` 一致 |
| `owner=me` | 仅允许 `owner=me`，未登录 401 | `SearchParams.owner`、`fetchSkills` | 符合 US-702B |
| 趋势时间序列 | `GET /api/v1/stats/trends` 返回 `trends` + `days` | `StatsTrendsResponse`、`useStatsTrends` | `date`/`downloads` 一致 |
| Top 下载 | `GET /api/v1/stats/top` | `fetchStatsTop` | 前端类型可窄于后端；多出的字段不影响解析 |
| 依赖树 | `GET /api/v1/skills/.../deps?version=` | `fetchDependencyTree` | 一致 |
| 下载包 URL | `.../versions/.../download` | `fetchSkillPackageDownloadUrl` | 一致 |

**代码锚点（便于复核）**：

- `skillhub/src/skillhub/api/v1/skills.py` — `list_skills` 与 `owner=me` 校验。
- `skillhub/src/skillhub/api/v1/stats.py` — `download_trends`、`record_download_log`。
- `skillhub/web/src/api/client.ts`、`skillhub/web/src/api/types.ts`。
- `skillhub/web/src/pages/MySkills.tsx` — 个人列表数据入口。

---

## 4. Must-fix（阻塞级：需求/架构与实现不一致）

### 4.1 趋势统计的权限边界（US-702A / 架构 v1.1 §8.1）

- **PRD（US-702A）**：仅统计**有效权限范围内**数据，不得返回超出调用者权限边界的数据集。
- **架构 v1.1**：权限矩阵中 **VIEWER** 对「个人/团队/全局趋势」为禁止（❌）。
- **实现**：`StatsService.get_download_trends` 对 `download_logs` 做**全量时间聚合**，未按用户/团队/角色裁剪；集成测试约定 **VIEWER 可对 `/stats/trends` 返回 200**。

**建议**：以 PRD/架构为单一事实来源时，应实现**按角色裁剪的查询**（或拒绝 VIEWER），并同步修订测试；若产品决定「任意登录用户可见全站趋势」，则应**升版 PRD 与架构矩阵**，避免三方文档互相矛盾。

### 4.2 趋势响应 JSON 形态与架构说明不一致

- **架构 v1.1 §6.2 建议**：`items` + `scope` + `days`。
- **实现与前端**：`trends` + `days`，无 `scope`。

前后端**彼此一致**，但与**已发布架构示例**不一致。应二选一：**升版架构/OpenAPI** 以匹配实现，或 **调整 API 与前端**（需评估破坏性变更）。

### 4.3 `days` 查询参数上限

- **架构 v1.1**：建议最大值 **90**，SLO 针对 `days<=90`。
- **实现**：`Query(..., le=365)`（见 `stats.py`）。

若维持 365，应回写架构与 PRD；若坚持 90，应改校验与相关测试。

---

## 5. Should-fix（重要）

### 5.1 `POST /api/v1/download-logs` 的「内部受控」模型

- **架构 v1.1 §6.4.1**：建议独立 confidential client、专用 scope/角色等**内部写身份**。
- **实现**：`require_role(Role.DEVELOPER)`，与「仅内部服务账号」叙述不完全一致。

建议在实现或文档中统一口径（产品安全边界）。

### 5.2 PRD v1.0 API 表与实现路径差异

| PRD v1.0 表列 | 当前实现（示例） |
|---------------|------------------|
| `POST /api/v1/skills/resolve` | `POST /api/v1/resolve` |
| `GET .../versions/{ver}/dependencies` | `GET /api/v1/skills/{name}/deps?version=` |
| `GET .../dependents` | `GET /api/v1/skills/{name}/rdeps` |
| `GET /api/v1/skills/{name}/stats` | 未见对等端点（另有全局 `stats/top`、`stats/trends`） |

Web 已按实现路径编写；**对外契约文档**建议单列「权威路径」表，避免集成方按 v1.0 表调用失败。

### 5.3 统计页「Agent 分布」仍为虚构数据

- **位置**：`skillhub/web/src/pages/StatsPanel.tsx` 中 `agentDistData` 使用固定比例由 `totalDownloads` 派生，**非后端聚合**。
- **张力**：架构 v1.1「真实数据优先」与页面上其他真实统计并存时，易造成**误导**。

建议：提供 `agent_type` 聚合 API、或标注「示意」、或移除该图。

---

## 6. Nice-to-have

- `/stats/top` 是否需登录：与「统计类接口统一需认证」策略对齐时，可评估收紧。
- 前端 `request()` 错误体与后端 `detail` / `{ error: { message } }` 形态需长期保持一致性（健壮性）。

---

## 7. 综合评分与建议决策

| 维度 | 评分（1–5） | 说明 |
|------|------------|------|
| 前后端字段契约 | 4 | 主流程一致；趋势命名与文档示例有偏差 |
| PRD/架构一致性 | 3 | 趋势权限、`scope`、`days`、download-logs 模型、部分 URL 需对齐 |
| 可追溯性 | 4 | v1.1 需求在代码中有落点；少数矩阵与测试与文档反向 |

**建议决策**：在声明「与 v1.1 架构一致」前，优先闭环 **§4.1**（与 US-702A 直接相关），并处理 **§4.2 / §4.3 / §5.2** 的文档或代码二选一；**§5.3** 建议在对外演示前处理。

---

## 8. 修订记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v1.0 | 2026-03-24 | 初稿：基于代码库快照的实施与文档一致性评审 |
