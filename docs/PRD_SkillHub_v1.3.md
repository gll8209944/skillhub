# SkillHub - 企业级 AI Skill 社区平台

## 产品需求文档 (PRD) v1.3

| 字段 | 内容 |
|------|------|
| **文档版本** | 1.3 |
| **产品名称** | SkillHub |
| **创建日期** | 2026-03-24 |
| **产品负责人** | 郭林林 |
| **状态** | Draft |
| **目标发布** | W6 / 评审闭环增量 |
| **基线文档** | `docs/PRD_SkillHub_v1.1.md` |
| **修订来源** | 三份实施评审报告（见 §1.1） |
| **关联架构** | `docs/系统架构设计_SkillHub_v1.0.md`、`docs/系统架构设计_SkillHub_v1.1.md` |

---

## 1. 执行摘要

`v1.3` 是在 `v1.1` 基线之上的一次**评审驱动增量修订**。

SkillHub Phase 1 MVP 与 v1.1 整改已全部交付（SH-01～SH-25 均为 DONE），但在实施评审中发现：代码实现与 PRD / 系统架构设计之间存在**权限语义冲突、API 路径漂移、响应契约不一致、内部写入口安全模型未收敛、统计页局部虚构数据**等问题。这些问题并非新增功能缺口，而是「已实现能力」与「已发布文档」之间的一致性裂缝——如果不在 PRD 层做出明确产品决策，将持续产生文档互相矛盾、集成方调用失败、安全审计受阻等风险。

本次修订的核心原则是：**以实施评审发现为输入，逐项做出产品级决策，统一代码、PRD、架构三方口径**。修订不扩张产品边界，不引入 Phase 2+ 的新功能，仅对已有能力做权威化、精确化和收敛化处理。

### 1.1 修订来源

本版修订基于以下三份实施评审报告的综合分析：

| 评审文档 | 聚焦范围 |
|----------|---------|
| `实现评审_SkillHub_全量实施与基线一致性_v1.0.md` | 全子系统对照、v1.1 七项整改闭环、数据模型与安全 |
| `实现评审_SkillHub_实施与文档一致性_前后端数据对接_v1.0.md` | 前后端 JSON 契约、趋势权限、响应形态、API 路径差异 |
| `SkillHub_实施与PRD及架构设计一致性报告_v1.0.md` | 跨版本（v1.0/v1.1）的实施与文档一致性汇总 |

---

## 2. 问题陈述

### 2.1 评审发现分类

三份评审报告共识别出以下问题：

| 等级 | 数量 | 典型问题 |
|------|:----:|---------|
| Must-fix（阻塞级） | 3 | 趋势 API 权限语义与 PRD/架构矛盾；趋势响应 JSON 形态不一致；`days` 上限 90 vs 365 |
| Should-fix（重要） | 3 | `download-logs` 内部写安全模型未收敛；PRD v1.0 API 路径表与实现漂移；统计页 Agent 分布虚构 |
| Nice-to-have | 2 | `/stats/top` 是否需登录；前端错误体形态长期一致性 |

### 2.2 为什么必须在 PRD 层解决

这些问题的共同特征是：**代码已实现，但 PRD 或架构文档中的表述与实现不一致**。仅修改代码无法解决问题——因为不清楚「谁才是权威」。必须在 PRD 层做出单一产品决策，才能同步驱动架构文档和代码修正。

---

## 3. 目标与目的

### 3.1 本次修订目标

| 目标 | 描述 | 优先级 |
|------|------|--------|
| **OBJ-1.3-A** | 闭环趋势 API 的权限策略：明确各角色可见的数据范围，消除 PRD / 架构 / 代码三方矛盾 | P1 |
| **OBJ-1.3-B** | 确立趋势 API 的权威响应契约，统一 JSON 字段名和参数约束 | P1 |
| **OBJ-1.3-C** | 确立 SkillHub API 权威路径表，替代 PRD v1.0 附录中已过时的端点列表 | P1 |
| **OBJ-1.3-D** | 收敛 `download-logs` 内部写入口的安全模型，做出 Phase 1 可落地决策 | P2 |
| **OBJ-1.3-E** | 对统计页 Agent 分布图做产品定性：提供真实数据 API 或移除虚构图表 | P2 |
| **OBJ-1.3-F** | 确定 `/stats/top` 的认证策略，统一统计类接口的访问控制口径 | P3 |

### 3.2 非目标

- 不引入 Phase 2+ 的新功能（评论、评分、推荐、多组织、审批等）
- 不改变技术栈选型或部署架构
- 不新增用户故事中未覆盖的全新能力
- 本次修订不涉及前端 UI 重设计，仅涉及数据源和接口调整

---

## 4. 目标用户与受益对象

| 用户/角色 | 关注点 | 本次收益 |
|----------|--------|---------|
| **集成开发者（CLI / 第三方）** | API 路径和响应契约的稳定性与可预测性 | 获得权威 API 路径表和明确的响应 JSON 规范 |
| **Skill 开发者** | 统计数据真实性与个人数据可见性 | 趋势权限明确化，Agent 分布不再误导 |
| **安全/合规审计方** | 权限矩阵与实现一致性 | 统计和内部写接口的角色约束在 PRD 层显式化 |
| **平台管理员** | 文档与代码的单一事实来源 | PRD 成为权威，消除"以哪个文档为准"的混乱 |

---

## 4.1 v1.3 增量需求 ID 命名约定

本版修订在 v1.0/v1.1 已建立的 ID 体系上引入以下增量规则：

| 模式 | 含义 | 示例 | 说明 |
|------|------|------|------|
| `US-{NNN}{A}-R{N}` | 既有 DR 的**修正决策（Rectification）** | US-702A-R1 | 对 v1.1 US-702A 的权限策略做出 PRD 层裁决 |
| `US-{NNN}{C}` | 既有 DR 系列的**新增子需求** | US-702C | 与 v1.1 的 US-702A/US-702B 同级的全新能力 |
| `NFR-{CATEGORY}-{NNN}` | 非功能需求（沿用 v1.1 模式） | NFR-CONTRACT-001 | API 契约治理类非功能需求 |

**追溯规则**：
- 所有 `-R{N}` 修正决策继承其父 DR 的 OR 归属（如 US-702A-R1 归属 OR-6.2）
- 所有新增 DR/NFR 必须在 `Master_RTM.json` 中注册，并指定 `verification_method`
- ID 命名不得与已有 v1.0/v1.1 ID 冲突

---

## 5. 用户故事与需求

### 5.1 功能需求

#### US-702A-R1: 趋势统计的权限策略修订

> **OR 归属**：OR-6.2（可信统计与个人仪表盘） | **verification_method**：Test

作为产品负责人，
我需要在 PRD 层明确趋势 API 的角色可见性策略，
以便代码、测试和架构矩阵统一执行同一套规则。

**背景**：
- PRD v1.1 (US-702A) 要求「仅统计有效权限范围内数据」。
- 架构 v1.1 §8.1 权限矩阵中 VIEWER 对趋势为 ❌。
- 当前实现：全库按日聚合，未按角色裁剪；测试允许 VIEWER 200。

**产品决策**：

Phase 1 趋势 API 采用**「全站公开统计」策略**：

| 角色 | 趋势可见性 | 说明 |
|------|:----------:|------|
| ADMIN | ✅ 全站 | 可见全站聚合趋势 |
| TEAM_LEAD | ✅ 全站 | 同上（Phase 1 无团队维度） |
| DEVELOPER | ✅ 全站 | 同上 |
| VIEWER | ❌ 禁止 | 不允许查看统计趋势 |
| 未认证 | ❌ 禁止 | 不允许查看统计趋势 |

**验收标准：**

- `GET /api/v1/stats/trends` 必须要求认证，VIEWER 返回 `403 Forbidden`。
- DEVELOPER、TEAM_LEAD、ADMIN 可查看全站聚合趋势。
- Phase 1 无需实现团队/个人级数据裁剪，但 `scope` 字段为 Phase 2 预留。
- 更新架构 v1.1 §8.1 权限矩阵中「查看个人趋势统计」行：DEVELOPER 改为 ✅。
- 相关集成测试同步修改：VIEWER 对 `/stats/trends` 断言 403。

**决策理由**：
Phase 1 为单组织部署，全站下载趋势不构成敏感数据泄露；但 VIEWER 定位为「仅浏览公开元数据」，不应获得统计分析能力。此决策在保护最低权限原则的同时，避免了过度投入团队/个人级数据裁剪的开发成本。

#### US-702A-R2: 趋势 API 响应契约权威化

> **OR 归属**：OR-6.2（可信统计与个人仪表盘） | **verification_method**：Test

作为前端开发者或集成方，
我需要一个明确的趋势 API 响应 JSON 规范，
以便前后端和集成方共用一份契约。

**背景**：
- 架构 v1.1 §6.2 建议响应为 `{ items, scope, days }`。
- 当前实现和前端使用 `{ trends, days }`，无 `scope`。
- 前后端之间彼此一致，但与架构文档不一致。

**产品决策 — 权威契约**：

```json
{
  "days": 30,
  "scope": "global",
  "trends": [
    { "date": "2026-03-01", "downloads": 4 },
    { "date": "2026-03-02", "downloads": 0 }
  ]
}
```

**验收标准：**

- 响应顶层字段名为 `trends`（保持与前端现有实现一致），不使用 `items`。
- 新增 `scope` 字段，Phase 1 固定返回 `"global"`，Phase 2 可扩展为 `"personal"` / `"team"`。
- 架构 v1.1 §6.2 的示例 JSON 应升版为与本 PRD 一致。
- 前端无需改动现有字段解析（`trends` 已在使用中）。

#### US-702A-R3: `days` 参数约束权威化

> **OR 归属**：OR-6.2（可信统计与个人仪表盘） | **verification_method**：Test

作为 API 消费者，
我需要知道 `days` 参数的有效范围，
以便正确使用趋势查询。

**背景**：
- 架构 v1.1 建议最大值 90，SLO 针对 `days<=90`。
- 当前实现允许 `days<=365`。

**产品决策**：

| 参数 | 值 |
|------|-----|
| 默认值 | 30 |
| 最小值 | 1 |
| 最大值 | 90 |
| SLO | `days<=90` 时 P95 <= 500ms |

**验收标准：**

- API 层校验 `days` 范围为 `[1, 90]`，超出返回 `422 Unprocessable Entity`。
- 前端 days 选择器上限调整为 90。
- 架构文档 SLO 保持 `days<=90`，不再需要额外说明。

#### US-701A-R1: 内部写入口安全模型收敛

> **OR 归属**：OR-6.2（可信统计与个人仪表盘） | **verification_method**：Test

作为安全负责人，
我需要明确 `POST /api/v1/download-logs` 的访问控制模型，
以便在 Phase 1 落地可实施的安全方案。

**背景**：
- 架构 v1.1 §6.4.1 建议独立 confidential client + 专用 scope `downloadlog:write`。
- 当前实现使用 `require_role(Role.DEVELOPER)`，即所有 DEVELOPER+ 角色均可调用。

**产品决策**：

Phase 1 采用**角色 + 来源标注**模型：

| 约束 | Phase 1 实现 | Phase 2 可选演进 |
|------|-------------|-----------------|
| 认证 | 必须携带有效 JWT | 不变 |
| 最低角色 | DEVELOPER | 不变 |
| 来源标注 | `source` 字段必填，写入 `download_logs.source` | 加入 client_id / scope 校验 |
| 审计 | 记录 `request_id`、`user_id`、`source`、`agent_type` | 不变 |
| 幂等性 | 非幂等（重复调用产生新记录），文档明确说明 | 不变 |

**验收标准：**

- `POST /api/v1/download-logs` 至少要求 DEVELOPER 角色。
- 请求体必须包含 `source` 字段（如 `"cli-install"` / `"internal-sync"`），否则返回 422。
- VIEWER 和未认证请求返回 401/403。
- 架构 v1.1 §6.4.1 中关于 confidential client 的描述改为「Phase 2 可选演进方案」。
- 写入的记录与主下载链路共用同一张 `download_logs` 表和同一套字段规范。

**决策理由**：
Phase 1 为单组织部署，DEVELOPER 角色已是「可发布 / 可下载」的可信用户；引入独立 confidential client 需要额外 Keycloak 配置和 CI 联调成本，在当前规模下 ROI 不高。通过强制 `source` 标注，既满足审计需求，又降低实施门槛。

#### US-702C: Agent 类型分布统计

> **OR 归属**：OR-6.2（可信统计与个人仪表盘） | **verification_method**：Test

作为 Skill 开发者或管理员，
我希望统计面板中的 Agent 分布图展示真实数据，
以便了解 Skill 被 Cursor 和 Claude Code 分别使用的情况。

**背景**：
- 当前 `StatsPanel.tsx` 中的 `agentDistData` 使用固定比例（由 `totalDownloads` 按硬编码百分比派生），与真实下载数据无关。
- 架构 v1.1 的「真实数据优先」原则与前端虚构数据存在体验与诚信风险。
- 后端 `download_logs` 表中 `agent_type` 字段已有数据，但缺少聚合 API。

**产品决策**：

提供 `GET /api/v1/stats/distribution` 聚合 API，前端改为消费真实数据。

**验收标准：**

- 新增 `GET /api/v1/stats/distribution` 接口，返回按 `agent_type` 分组的下载量统计。
- 权限要求与趋势 API 一致：DEVELOPER+ 可访问，VIEWER / 未认证返回 403。
- 响应格式：

```json
{
  "total": 1234,
  "distribution": [
    { "agent_type": "cursor", "count": 800 },
    { "agent_type": "claude_code", "count": 300 },
    { "agent_type": "cli", "count": 100 },
    { "agent_type": "web", "count": 30 },
    { "agent_type": "internal", "count": 4 }
  ]
}
```

- 前端 `StatsPanel` 的 Agent 分布图改为调用该接口，移除硬编码比例逻辑。
- 当数据量为零时显示空态而非虚构图表。

### 5.2 API 契约需求

#### NFR-CONTRACT-001: 权威 API 路径表

> **OR 归属**：OR-7.1（交付质量与安全回归保障） | **verification_method**：Inspection

PRD v1.0 §14.3 的端点汇总表中存在多处与实现不一致的路径。本节确立 **权威 API 路径表**，替代 v1.0 附录中已过时的端点列表。

**以下为 SkillHub Phase 1 + v1.1 + v1.3 的完整权威端点清单**：

| 方法 | 路径 | 认证 | 说明 | 变更说明 |
|------|------|:---:|------|---------|
| GET | `/health` | N | 健康检查 | 不变 |
| GET | `/api/v1/public-config` | N | 公共配置（Keycloak 等） | v1.0 未列出 |
| GET | `/api/v1/skills` | N | Skill 列表（分页、筛选、排序、`owner=me`） | 不变 |
| GET | `/api/v1/skills/{name}` | N | Skill 详情 | 不变 |
| POST | `/api/v1/skills` | Y | 创建 Skill（上传包） | 不变 |
| POST | `/api/v1/skills/{name}/versions` | Y | 发布新版本 | 不变 |
| GET | `/api/v1/skills/{name}/versions` | N | 版本列表 | v1.0 未显式列出 |
| GET | `/api/v1/skills/{name}/versions/{ver}/download` | Y | 下载 Skill 包（DEVELOPER+） | 不变 |
| GET | `/api/v1/skills/{name}/deps` | N | 查看依赖列表（支持 `?version=` 参数） | **v1.0 路径为 `.../versions/{ver}/dependencies`，v1.3 以实现为准** |
| GET | `/api/v1/skills/{name}/rdeps` | N | 反向依赖查询 | **v1.0 路径为 `.../dependents`，v1.3 以实现为准** |
| POST | `/api/v1/resolve` | Y | 批量解析依赖（返回安装计划） | **v1.0 路径为 `/api/v1/skills/resolve`，v1.3 以实现为准** |
| GET | `/api/v1/stats/top` | Y* | Top 下载排行 | **v1.3 新增认证要求，见 §5.3** |
| GET | `/api/v1/stats/trends` | Y | 下载趋势时间序列（DEVELOPER+） | v1.1 新增，v1.3 精确化权限 |
| GET | `/api/v1/stats/distribution` | Y | Agent 类型分布统计（DEVELOPER+） | **v1.3 新增** |
| POST | `/api/v1/download-logs` | Y | 内部受控下载事件写入（DEVELOPER+） | v1.1 新增，v1.3 精确化安全模型 |
| GET | `/api/v1/marketplace.json` | N | Claude Code 兼容 marketplace | 不变 |
| GET | `/api/v1/marketplace` | N | Marketplace 聚合数据 | v1.0 未显式列出 |

**注**：

- v1.0 中 `GET /api/v1/skills/{name}/stats`（单 Skill 统计）在当前实现中**不存在**，由 `stats/top` + `stats/trends` 替代。本条正式标记为**已废弃**，不再作为 API 承诺。
- v1.0 中 `/api/v1/categories` 和 `/api/v1/tags` 在当前实现中**不存在**，标记为 **Phase 2 延后**。
- 标记 `Y*` 表示 v1.3 新增的认证要求变更，详见 §5.3。

### 5.3 统计接口统一认证策略

#### NFR-STAT-001: 统计类接口统一需认证

> **OR 归属**：OR-6.2（可信统计与个人仪表盘） | **verification_method**：Test

作为安全负责人，
我希望所有统计类接口保持一致的认证策略，
以便避免部分统计接口可匿名访问、部分不可的混乱状态。

**背景**：
- `GET /stats/trends` 已要求认证。
- `GET /stats/top` 当前可无认证访问。
- `GET /stats/distribution`（v1.3 新增）需要认证。

**产品决策**：

所有 `/api/v1/stats/*` 路径下的接口统一要求认证，最低角色为 DEVELOPER。

| 接口 | 认证前 (v1.1) | 认证后 (v1.3) |
|------|:---:|:---:|
| `GET /stats/top` | 无需认证 | **DEVELOPER+** |
| `GET /stats/trends` | 已需认证 | DEVELOPER+（精确化 VIEWER 403） |
| `GET /stats/distribution` | 不存在 | **DEVELOPER+** |

**验收标准：**

- `GET /stats/top` 增加认证要求，VIEWER 和未认证请求返回 403/401。
- 前端在未登录态下隐藏统计相关入口或显示「登录后可查看」引导。
- RBAC E2E 中补充 VIEWER 对 `/stats/top` 的越权断言。

---

## 6. 更新后的 RBAC 权限矩阵

本矩阵整合 v1.0、v1.1、v1.3 的全部权限决策，作为 Phase 1 的**权威矩阵**：

| 操作 | ADMIN | TEAM_LEAD | DEVELOPER | VIEWER | 未认证 |
|------|:-----:|:---------:|:---------:|:------:|:-----:|
| 浏览 Skill 列表（Web） | ✅ | ✅ | ✅ | ✅ | ✅ |
| 搜索 Skill | ✅ | ✅ | ✅ | ✅ | ✅ |
| 查看 Skill 详情 | ✅ | ✅ | ✅ | ✅ | ✅ |
| 下载 Skill 包 | ✅ | ✅ | ✅ | ❌ | ❌ |
| 发布 Skill | ✅ | ✅ | ✅ | ❌ | ❌ |
| 更新自己的 Skill | ✅ | ✅ | ✅ | ❌ | ❌ |
| 管理他人 Skill | ✅ | ✅* | ❌ | ❌ | ❌ |
| 调用 `owner=me` | ✅ | ✅ | ✅ | ❌ | ❌ |
| **查看 Top 下载排行** | ✅ | ✅ | ✅ | ❌ | ❌ |
| **查看全站下载趋势** | ✅ | ✅ | ✅ | ❌ | ❌ |
| **查看 Agent 分布统计** | ✅ | ✅ | ✅ | ❌ | ❌ |
| **调用 download-logs 写入口** | ✅ | ✅ | ✅ | ❌ | ❌ |
| 用户管理 | ✅ | ❌ | ❌ | ❌ | ❌ |
| 系统配置 | ✅ | ❌ | ❌ | ❌ | ❌ |

\* TEAM_LEAD 仅限本团队范围

**与 v1.1 的差异高亮**：
- 「查看个人趋势统计」改为「查看全站下载趋势」，DEVELOPER 从 ❌ 改为 ✅（Phase 1 无团队/个人维度，DEVELOPER 可看全站趋势）。
- 新增「查看 Top 下载排行」行，v1.3 收紧为 DEVELOPER+。
- 新增「查看 Agent 分布统计」行。
- 「调用 download-logs 写入口」的 TEAM_LEAD/DEVELOPER 从「受控」明确为 ✅。

---

## 7. 详细需求清单

| 需求 ID | 来源评审条目 | 对应 DR/NFR | OR 归属 | 受影响子系统 | 需求描述 | 类型 | 优先级 | verification_method |
|---------|------------|------------|---------|-------------|---------|------|--------|:---:|
| PRD-1.3-001 | Must-fix §4.1 | US-702A-R1 | OR-6.2 | SS-API, SS-AUTH, SS-QA | 趋势 API 增加 VIEWER 403，统一角色矩阵 | 安全/权限 | P1 | Test |
| PRD-1.3-002 | Must-fix §4.2 | US-702A-R2 | OR-6.2 | SS-API, SS-WEB | 趋势响应增加 `scope` 字段，字段名保持 `trends` | 契约 | P1 | Test |
| PRD-1.3-003 | Must-fix §4.3 | US-702A-R3 | OR-6.2 | SS-API, SS-WEB | `days` 上限从 365 改为 90 | 约束 | P1 | Test |
| PRD-1.3-004 | Should-fix §5.1 | US-701A-R1 | OR-6.2 | SS-API, SS-AUTH | `download-logs` 强制 `source` 字段，维持 DEVELOPER 角色 | 安全 | P2 | Test |
| PRD-1.3-005 | Should-fix §5.2 | NFR-CONTRACT-001 | OR-7.1 | SS-API, SS-CLI, SS-WEB | 确立权威 API 路径表，废弃 v1.0 过时路径 | 文档/契约 | P1 | Inspection |
| PRD-1.3-006 | Should-fix §5.3 | US-702C | OR-6.2 | SS-API, SS-WEB | 新增 Agent 分布聚合 API，移除前端虚构图表 | 功能 | P2 | Test |
| PRD-1.3-007 | Nice-to-have | NFR-STAT-001 | OR-6.2 | SS-API, SS-WEB, SS-QA | `/stats/top` 统一收紧为 DEVELOPER+ | 安全 | P3 | Test |

---

## 8. 成功指标

### 8.1 一致性指标

| 指标 | 目标 | 说明 |
|------|------|------|
| PRD / 架构 / 代码 API 路径一致率 | 100% | 所有已实现端点与 PRD §5.2 权威表完全一致 |
| 权限矩阵三方一致率 | 100% | PRD §6 矩阵、架构文档矩阵、代码 RBAC 判断、E2E 测试断言四方一致 |
| 统计页真实数据率 | 100% | 统计面板所有图表均消费后端聚合 API，不含前端虚构数据 |

### 8.2 工程指标

| 指标 | 目标 | 说明 |
|------|------|------|
| VIEWER 越权趋势 API 断言 | 403 返回、无副作用 | RBAC E2E 覆盖 |
| Agent 分布 API P95 响应时间 | <= 500ms | 简单聚合查询 |
| 趋势 API `days=91` 拒绝率 | 100% | 参数校验 422 |

---

## 9. 范围定义

### 9.1 In Scope

- 趋势 API 权限策略明确化与代码修正
- 趋势 API 响应增加 `scope` 字段
- `days` 上限从 365 改为 90
- `download-logs` 强制 `source` 字段
- 确立权威 API 路径表
- 新增 Agent 分布聚合 API
- `/stats/top` 认证收紧
- 架构 v1.1 同步升版以反映上述决策

### 9.2 Out of Scope

- Phase 2+ 功能（评论、推荐、多组织等）
- 团队级 / 个人级趋势裁剪（Phase 2 演进）
- `download-logs` 独立 confidential client 方案（Phase 2 可选）
- 单 Skill 级统计 API（已废弃）
- 前端 UI 重设计

---

## 10. 技术与实现考量

### 10.1 趋势权限实施

- API 层在路由中增加 `require_role(Role.DEVELOPER)` 对 `/stats/trends`。
- 现有 VIEWER 相关集成测试需同步修改断言（200 → 403）。
- 前端根据角色控制统计页入口可见性。

### 10.2 Agent 分布 API 实施

- 基于 `download_logs` 表的 `agent_type` 字段做 `GROUP BY` 聚合。
- 查询应添加时间窗口（默认全量），避免无界查询。
- 可选加入 Redis 缓存（TTL 5min），与趋势 API 缓存策略保持一致。

### 10.3 `days` 参数修改影响

- 后端 `Query(..., le=365)` 改为 `Query(..., ge=1, le=90)`。
- 前端 days 选择器移除 90 以上选项。
- 如存在历史测试用例使用 `days=365`，需同步修改。

### 10.4 架构文档同步

本 PRD 发布后，应同步升版以下文档：

| 文档 | 修改内容 |
|------|---------|
| 系统架构设计 v1.1 → v1.2 | §6.2 趋势响应示例对齐 `trends` + `scope`；§8.1 矩阵更新；§6.4.1 confidential client 改为 Phase 2 可选 |
| W5 ICR 偏差更新 | 删除或修正「Marketplace Mock 列表」已过时偏差描述 |

---

## 11. 里程碑与交付建议

| 阶段 | 交付内容 | 建议顺序 |
|------|---------|---------|
| M1 | PRD-1.3-001 趋势权限 + PRD-1.3-003 `days` 上限 + PRD-1.3-005 权威路径表 | 第 1 优先（阻塞级闭环） |
| M2 | PRD-1.3-002 响应契约 `scope` 字段 + PRD-1.3-004 `source` 字段 | 第 2 优先 |
| M3 | PRD-1.3-006 Agent 分布 API + PRD-1.3-007 `/stats/top` 收紧 | 第 3 优先 |

---

## 12. 风险与缓解

| 风险 | 可能性 | 影响 | 缓解方案 |
|------|--------|------|---------|
| `/stats/top` 收紧影响未登录用户首页体验 | 中 | 首页热门排行不可见 | 保留公开的 Marketplace 聚合 API 提供热门列表（不含详细统计） |
| Agent 分布 API 在数据量极少时图表空洞 | 低 | 统计页视觉单薄 | 数据量不足时显示「数据积累中」空态，不显示误导性图表 |
| `days` 上限修改影响已有前端调用 | 低 | 前端偶发 422 错误 | 前端 days 选择器同步修改，不存在用户手动输入 >90 的场景 |
| 权威路径表发布后第三方已按旧路径集成 | 低 | 调用失败 | 在 API 文档中标注迁移说明和旧路径废弃时间线 |

---

## 13. 依赖与假设

### 13.1 依赖

- 现有 RBAC 中间件支持路由级角色校验（已具备）
- `download_logs.agent_type` 字段已有数据写入（已具备）
- 前端可通过角色判断控制页面元素可见性（已具备）

### 13.2 假设

- Phase 1 全站趋势数据不构成商业敏感信息，对 DEVELOPER 开放可接受
- `source` 字段的枚举值在 Phase 1 不做强制校验，仅要求非空
- Agent 分布 API 的全量聚合在 Phase 1 数据规模下性能可接受

---

## 14. 决策闭环与后续观察项

| 议题 | 当前结论 | 状态 | 后续观察 |
|------|---------|------|---------|
| 趋势 API 是否支持团队/个人级裁剪 | Phase 1 不支持，`scope` 固定为 `global` | 已闭环 | Phase 2 引入团队维度后扩展 |
| `download-logs` 是否引入 confidential client | Phase 1 不引入，以角色 + `source` 标注替代 | 已闭环 | Phase 2 可选引入 |
| `GET /api/v1/skills/{name}/stats` 是否保留 | 正式废弃，由 `stats/top` + `stats/trends` + `stats/distribution` 替代 | 已闭环 | 无 |
| `/stats/top` 是否可匿名访问 | v1.3 收紧为 DEVELOPER+，与其他统计接口一致 | 已闭环 | 若首页需要热门列表，使用 Marketplace 聚合 API |
| 统计页 Agent 分布是否保留 | 保留，改为消费真实后端数据 | 已闭环 | 数据不足时显示空态 |
| PRD v1.0 中已过时 API 路径如何处理 | 以 v1.3 §5.2 权威表为准，v1.0 附录路径标记为 superseded | 已闭环 | 后续 PRD 版本不再重复维护附录路径表 |

---

## 15. 修订映射

### 15.1 v1.1 -> v1.3 增量变更

| v1.1 基线能力 | v1.3 修订 |
|--------------|----------|
| 趋势 API 权限由架构矩阵定义，未在 PRD 显式裁决 | PRD 层明确：DEVELOPER+ 可看全站趋势，VIEWER 403 |
| 趋势响应 JSON 字段由实现定义 | PRD 层确立权威契约：`trends` + `scope` + `days` |
| `days` 上限由实现定义（365） | PRD 层收敛为 90，与架构 SLO 对齐 |
| `download-logs` 安全模型由架构建议定义 | PRD 层裁决：Phase 1 DEVELOPER + `source`，confidential client Phase 2 可选 |
| API 路径以 v1.0 附录表为参考 | PRD 层确立权威路径表，3 条路径以实现为准更新 |
| Agent 分布图无 API，前端虚构 | 新增 `stats/distribution` API，前端改为真实消费 |
| `/stats/top` 可匿名访问 | 统一收紧为 DEVELOPER+ |

### 15.2 v1.0 废弃项

| v1.0 内容 | v1.3 状态 |
|----------|----------|
| `GET /api/v1/skills/{name}/stats` | **已废弃** — 由 `stats/top` + `stats/trends` + `stats/distribution` 替代 |
| `POST /api/v1/skills/resolve` | **路径变更** — 权威路径为 `POST /api/v1/resolve` |
| `GET .../versions/{ver}/dependencies` | **路径变更** — 权威路径为 `GET /api/v1/skills/{name}/deps?version=` |
| `GET .../dependents` | **路径变更** — 权威路径为 `GET /api/v1/skills/{name}/rdeps` |
| `GET /api/v1/categories` | **延后** — Phase 2 |
| `GET /api/v1/tags` | **延后** — Phase 2 |

---

## 16. 结论

`PRD v1.3` 不是功能扩张，而是一次**评审驱动的产品决策收敛**。通过对三份实施评审报告中 Must-fix、Should-fix 条目逐项做出产品级裁决，本版修订实现了以下价值：

1. **权限矩阵统一**：统计接口的角色约束在 PRD 层显式化，消除了 PRD / 架构 / 代码三方矛盾。
2. **API 契约权威化**：确立了唯一的 API 路径表和响应 JSON 规范，后续各方以此为单一事实来源。
3. **安全模型落地化**：内部写入口的安全方案从「架构建议」落实为「可实施的 Phase 1 方案」。
4. **数据真实性保障**：统计页从「部分虚构」升级为「全部真实」，与平台「真实数据优先」原则一致。

完成本轮修订后，SkillHub 将从「功能已交付但文档存在裂缝」升级为「PRD / 架构 / 代码三方一致、可审计、可验证」的状态，为后续 Phase 2 扩展提供坚实基线。

---

## 17. 修订记录

| 版本 | 日期 | 修订人 | 说明 |
|------|------|--------|------|
| v1.0 | 2026-03-22 | 郭林林 | 初稿：Phase 1 MVP 产品基线 |
| v1.1 | 2026-03-23 | 郭林林 | W4 整改增量：趋势 API、owner=me、DOC-ICR、Code Splitting、CLI E2E、download-logs、RBAC E2E |
| v1.3 | 2026-03-24 | 郭林林 | 评审驱动增量：趋势权限闭环、响应契约权威化、API 路径表权威化、内部写安全收敛、Agent 分布 API、统计认证统一 |
