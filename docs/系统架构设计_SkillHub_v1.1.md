# SkillHub — 系统架构设计

## System Architecture Design

**企业级 AI Skill 社区平台 | FastAPI + React + PostgreSQL**

| 文档版本 | 状态 | 创建日期 | 密级 |
|---------|------|---------|------|
| V1.1 | Review-Fixed | 2026-03-23 | 内部 |

| 版本 | 日期 | 修订人 | 修订内容 |
|------|------|--------|---------|
| V1.0 | 2026-03-22 | 架构组 | 基于 `PRD_SkillHub_v1.0.md` 建立 Phase 1 架构基线 |
| V1.1 | 2026-03-23 | 架构组 | 基于 `PRD_SkillHub_v1.1.md` 增量修订：统计趋势 API、`owner=me`、内部受控 `download_logs` 写入口、SS-QA、DOC-ICR Gate、CLI E2E、RBAC 越权 E2E、前端 code splitting |

**关联文档**：

- 产品需求：`docs/PRD_SkillHub_v1.1.md`
- 追溯矩阵：`docs/se/Master_RTM.json`
- 评审记录：`docs/评审_系统架构设计_SkillHub_v1.1_20260323.md`
- 上一版架构基线：`docs/系统架构设计_SkillHub_v1.0.md`

---

## 1. 架构目标与范围

本版架构设计不是重构 SkillHub Phase 1 的整体技术路线，而是在既有 MVP 基线之上，对 `PRD v1.1` 的 7 项整改需求做可实现、可验证、可演进的架构补齐。设计重点如下：

1. 为统计面板提供真实可审计的时间序列能力，而非本地派生或模拟趋势。
2. 为个人仪表盘补齐最小可交付的数据入口，即“我发布的 Skill”查询。
3. 将 `download_logs` 写入从隐式 service 内部能力提升为显式、受控的内部 HTTP 契约。
4. 在架构层补充测试与交付质量子系统 `SS-QA`，承接 DOC-ICR、CLI E2E 与 RBAC 越权回归。
5. 对 Web 前端增加懒加载与路由级分块策略，避免统计能力反向拖累首页体验。

本版保持不变的前提：

- 后端继续采用模块化单体 `FastAPI + SQLAlchemy + PostgreSQL`。
- 认证与授权继续采用 `Keycloak + OIDC/JWT + RBAC`。
- Skill 包分发、依赖解析、Claude Code 集成等既有架构边界保持不变。
- 不在本轮引入新的部署形态、OLAP 系统、微服务拆分和管理后台。

---

## 2. 架构驱动需求

### 2.1 DR / NFR 驱动清单

| PRD 项 | ID | 类型 | 需求摘要 | 影响子系统 |
|--------|----|------|---------|-----------|
| PRD-1.1-001 | US-702A | DR | 提供 `GET /api/v1/stats/trends` 真实时间序列统计 | SS-API, SS-WEB, SS-INFRA |
| PRD-1.1-002 | US-702B | DR | 提供 `GET /api/v1/skills?owner=me` 并支撑个人仪表盘 | SS-API, SS-WEB, SS-AUTH |
| PRD-1.1-006 | US-701A | DR | 提供内部受控 `download_logs` HTTP 写入口 | SS-API, SS-INFRA, SS-AUTH |
| PRD-1.1-003 | NFR-ICR-001 | NFR | DOC-ICR 强制化并纳入 Gate 7 | SS-QA |
| PRD-1.1-004 | NFR-PERF-001 | NFR | `recharts` / `framer-motion` 按需加载 | SS-WEB |
| PRD-1.1-005 | NFR-TEST-001 | NFR | Docker Compose + 后端 + CLI 的真实链路 E2E | SS-QA, SS-CLI, SS-INFRA, SS-API |
| PRD-1.1-007 | NFR-SEC-001 | NFR | RBAC 越权端到端验证与无副作用断言 | SS-QA, SS-AUTH, SS-API |

### 2.2 新增架构原则

| 原则 | 说明 |
|------|------|
| **真实数据优先** | 统计页面必须消费后端聚合结果，不允许用静态比例或本地伪造趋势代替真实能力 |
| **受控扩展优先** | 新增写接口仅对内部受控调用开放，优先复用现有认证、审计和持久化规则 |
| **门禁即架构** | DOC-ICR、CLI E2E、RBAC E2E 属于系统级质量能力，不作为“文档流程附属物”处理 |
| **性能隔离** | 统计图表与动画库不得拖累首页首屏，重型依赖必须与高频访问页面解耦 |
| **最小范围交付** | 个人仪表盘只实现 `owner=me` 列表与趋势入口，不提前建设完整 Profile 系统 |

---

## 3. 非功能需求与架构响应

| NFR ID | 目标 | 架构响应 | 响应子系统 |
|--------|------|---------|-----------|
| NFR-01 | API 响应时间 P95 < 500ms | `FastAPI async` + PG 索引 + Redis 热数据缓存 | SS-API, SS-INFRA |
| NFR-02 | 搜索响应 < 200ms | `tsvector + GIN` + 结果缓存 | SS-API, SS-INFRA |
| NFR-03 | 技能包下载 < 2s | MinIO + presigned URL + 本地校验 | SS-API, SS-INFRA, SS-CLI |
| NFR-09 | 凭证安全存储 | Keyring 优先，fallback `~/.skillhub/credentials.json` 权限 600 | SS-CLI, SS-AUTH |
| NFR-ICR-001 | DOC-ICR 缺失不得通过 Gate 7 | `SS-QA` 中新增文档门禁规则与模板约束 | SS-QA |
| NFR-PERF-001 | 主入口 gzip 体积下降 >= 15% | 统计路由/图表组件动态导入，首页禁止同步打入图表库 | SS-WEB |
| NFR-TEST-001 | CLI E2E 自动化通过率 >= 95%，单次执行 <= 15 分钟 | Nightly/Release Gate 执行独立 E2E 工作流，自动拉起 Compose 与 API，保留日志归档 | SS-QA, SS-CLI, SS-INFRA, SS-API |
| NFR-SEC-001 | 越权关键场景 >= 8 个且通过率 100% | `RBAC middleware` + 角色夹具 + 无副作用断言 + 401/403 区分 | SS-AUTH, SS-API, SS-QA |
| US-702A-SLO | `GET /api/v1/stats/trends` 在 `days<=90` 时 P95 <= 500ms | PostgreSQL 聚合 + 索引 + 热点缓存，避免全表扫描 | SS-API, SS-INFRA |

---

## 4. 子系统划分

### 4.1 子系统总览

本版系统共划分为 **4 类 8 个子系统**：

```text
SkillHub
├── 服务端业务子系统
│   ├── SS-API     后端 API 服务
│   ├── SS-DEP     依赖解析引擎
│   ├── SS-AUTH    认证与授权
│   └── SS-INFRA   基础设施层
├── 客户端子系统
│   ├── SS-CLI     CLI 工具
│   └── SS-WEB     Web 前端
├── 公共能力子系统
│   └── SS-PKG     包格式与兼容层
└── 质量保障子系统
    └── SS-QA      测试与交付质量
```

### 4.2 各子系统职责

| 子系统 | 职责 | 关联 DR/NFR |
|--------|------|------------|
| SS-API | Skill CRUD、搜索、详情、统计、内部写接口、marketplace.json | US-101~102, US-201~203, US-304, US-501, US-701, US-702, US-702A, US-702B, US-701A |
| SS-CLI | 登录、搜索、安装、只读命令、真实链路 E2E 被测对象 | US-101~103, US-201, US-203, US-301~307, US-351~355, US-601, NFR-TEST-001 |
| SS-WEB | 市场页、详情页、统计页、个人仪表盘、懒加载分块 | US-202, US-203, US-353, US-602, US-702, US-702A, US-702B, NFR-PERF-001 |
| SS-PKG | Skill 包规范、打包解包、格式转换、SHA256 | US-103, US-301, US-302, US-351 |
| SS-DEP | 依赖树解析、冲突检测、反向依赖查询 | US-351~355 |
| SS-AUTH | OIDC/JWT、角色映射、权限边界、越权场景认证夹具 | US-601~603, US-702B, US-701A, NFR-SEC-001 |
| SS-INFRA | PostgreSQL、Redis、MinIO、Keycloak、聚合查询与测试基础设施 | US-101, US-102, US-201, US-301, US-351, US-501, US-701, US-702, US-702A, US-701A, NFR-TEST-001 |
| SS-QA | DOC-ICR Gate、CLI E2E 工作流、RBAC 越权回归、证据归档 | NFR-ICR-001, NFR-TEST-001, NFR-SEC-001 |

### 4.3 新增子系统：SS-QA

| 属性 | 说明 |
|------|------|
| 职责 | 将“测试与交付质量”从零散脚本提升为架构层显式子系统 |
| 技术栈 | GitHub Actions / pytest / pnpm build / Markdown Gate |
| 产出 | DOC-ICR 模板校验、CLI E2E 工作流、RBAC E2E 工作流、日志归档 |
| 边界 | 不承载业务逻辑，不直接写业务数据库，仅消费被测环境和测试结果 |

`SS-QA` 是本轮最关键的架构增量。它的价值不在于“新增一个服务进程”，而在于让质量门禁具备明确职责归属和可追溯设计响应。

---

## 5. 分层架构

### 5.1 后端分层

```text
API Route Layer
  ├── /api/v1/skills
  ├── /api/v1/stats
  ├── /api/v1/download-logs   (internal)
  └── auth / marketplace / dependencies
Application Service Layer
  ├── SkillService
  ├── StatsService
  ├── DownloadLogService
  └── MarketplaceService
Domain / Policy Layer
  ├── RBAC policy
  ├── owner=me resolution policy
  └── internal-write policy
Repository Layer
  ├── SkillRepository
  ├── DownloadLogRepository
  └── AggregationRepository
Infrastructure Adapter Layer
  ├── PostgreSQL / Redis / MinIO
  └── Keycloak / JWKS
```

### 5.2 前端分层

```text
Route Layer
  ├── /marketplace
  ├── /skills/:name
  ├── /stats            (lazy)
  └── /me/published     (lazy or nested)
Container / Hook Layer
  ├── useSkillList
  ├── useStatsTrends
  ├── useMyPublishedSkills
  └── useAuth
Presentation Layer
  ├── cards / tables / charts
  └── skeleton / empty / error states
State Layer
  ├── React Query (server state)
  └── Zustand / URL query (light client state)
```

### 5.3 质量门禁分层

```text
Trigger Layer
  ├── PR merge
  ├── Nightly
  └── Release gate
Workflow Layer
  ├── DOC-ICR validation
  ├── CLI E2E workflow
  └── RBAC E2E workflow
Evidence Layer
  ├── test logs
  ├── artifacts
  └── review summaries
Decision Layer
  ├── pass
  ├── fail
  └── blocked release
```

### 5.4 质量子系统交互

| 发起方 | 接收方 | 交互内容 | 性质 |
|--------|--------|---------|------|
| SS-QA | SS-INFRA | 启动/销毁 Compose 依赖、准备测试数据 | 测试时交互 |
| SS-QA | SS-API | 启动 API、探活、执行真实 HTTP 调用 | 测试时交互 |
| SS-QA | SS-AUTH | 准备角色夹具、获取测试 token | 测试时交互 |
| SS-QA | SS-CLI | 执行登录/查询/安装等真实链路命令 | 测试时交互 |

---

## 6. 关键接口与交互设计

### 6.1 新增 / 变更接口总览

| 接口 | 方法 | 目的 | 调用方 | 鉴权要求 |
|------|------|------|--------|---------|
| `/api/v1/stats/trends` | GET | 返回按天聚合的下载趋势 | SS-WEB | 已认证；按角色裁剪范围 |
| `/api/v1/skills?owner=me` | GET | 返回当前用户发布的 Skill 列表 | SS-WEB | 已认证；owner 从 token 解析 |
| `/api/v1/download-logs` | POST | 内部受控写入下载事件 | 受控内部调用方 | 已认证 + 内部调用约束 |

### 6.2 `GET /api/v1/stats/trends`

**建议请求**：

```http
GET /api/v1/stats/trends?days=30
Authorization: Bearer <token>
```

**建议响应**：

```json
{
  "days": 30,
  "scope": "personal|team|global",
  "items": [
    { "date": "2026-03-01", "downloads": 4 },
    { "date": "2026-03-02", "downloads": 0 }
  ]
}
```

**架构约束**：

- `days` 默认为 30，最大值建议限制在 90。
- 聚合按自然日返回，空数据返回空数组，不返回伪造数据。
- `scope` 由角色与调用入口共同决定，防止前端误用。

### 6.3 `GET /api/v1/skills?owner=me`

**解析规则**：

1. 仅允许 `owner=me`，不允许任意用户 ID 或用户名替代。
2. 由 JWT `sub` / `preferred_username` 结合本地用户映射解析当前登录人。
3. 与现有分页、排序、状态过滤兼容。

**错误语义**：

- 未登录：`401 Unauthorized`
- 登录但无有效用户映射：`403 Forbidden` 或约定业务错误

### 6.4 `POST /api/v1/download-logs`（内部受控写入口）

**推荐定位**：

- 不是对外公开下载 API。
- 只供 SkillHub 内部编排链路或受控服务调用。
- 与现有 `download_logs` 落库逻辑、`download_count` 更新逻辑保持一致。

**访问控制**：

| 约束 | 说明 |
|------|------|
| 认证 | 必须带有效 token |
| 调用来源 | 仅允许受信客户端 / 内部服务账号 |
| 审计 | 写入 request_id、user_id、agent_type、source |
| 幂等 | 文档明确为非幂等事件写入，重复调用即新增事件 |

### 6.4.1 内部调用身份模型

Phase 1 建议采用以下受控身份模型：

1. 在 Keycloak 中为内部写入口建立独立 confidential client，例如 `skillhub-internal-writer`。
2. 仅接受带有专用 scope/role（如 `downloadlog:write`）的服务账号 token。
3. API 网关或应用层对来源网络再做二次收敛，可选使用 allowlist。
4. 拒绝来自 Web public client、CLI public client 或匿名请求的调用。

该方案优先于“仅靠约定的受信客户端”描述，因为它可以直接转化为可实现的认证配置与自动化测试夹具。

### 6.5 关键交互时序

#### 场景 A：统计页真实趋势加载

```text
SS-WEB -> SS-API: GET /api/v1/stats/trends?days=30
SS-API -> SS-AUTH: 校验 JWT / 角色
SS-API -> SS-INFRA: PG 聚合查询 + 可选 Redis 热缓存
SS-INFRA -> SS-API: 按天趋势结果
SS-API -> SS-WEB: JSON items[]
SS-WEB: 渲染图表 / 空态 / 错误态
```

#### 场景 B：个人仪表盘加载“我的 Skill”

```text
SS-WEB -> SS-API: GET /api/v1/skills?owner=me&page=1
SS-API -> SS-AUTH: 解析当前用户
SS-API -> SS-INFRA: 查询 owner = current_user 的 skills
SS-API -> SS-WEB: 分页结果
```

#### 场景 C：内部受控下载事件写入

```text
Internal Caller -> SS-API: POST /api/v1/download-logs
SS-API -> SS-AUTH: 校验内部调用身份
SS-API -> SS-INFRA: 写 download_logs + 更新计数 / 缓存
SS-API -> Internal Caller: 202/201
```

#### 场景 D：Nightly / Release Gate 质量验证

```text
SS-QA -> SS-INFRA: 启动 Docker Compose 依赖
SS-QA -> SS-API: 启动后端
SS-QA -> SS-CLI: 执行真实命令链路
SS-QA -> SS-AUTH / SS-API: 执行 RBAC 越权 E2E
SS-QA -> Docs: 校验 DOC-ICR 结构
SS-QA -> Artifact Store: 归档日志和报告
```

---

## 7. 数据架构

### 7.1 关键数据实体

| 实体 | 作用 | 本版变化 |
|------|------|---------|
| `skills` | Skill 元数据主表 | 支撑 `owner=me` 查询 |
| `skill_versions` | 版本信息 | 无结构性变化 |
| `download_logs` | 下载事件事实表 | 支撑趋势聚合、内部写入口、审计增强 |
| `users` | 用户映射 | 支撑 owner 解析与角色范围判断 |

### 7.2 `download_logs` 设计约束

建议保留以下字段语义：

| 字段 | 说明 |
|------|------|
| `skill_id` | 必填，关联 Skill |
| `version_id` | 可选，关联具体版本 |
| `user_id` | 必填，保证可追溯 |
| `agent_type` | `cursor/claude_code/cli/web/internal` |
| `source` | 事件来源标识，区分主下载链路与内部受控入口 |
| `downloaded_at` | 下载时间 |

### 7.3 聚合与索引

为满足 `US-702A`，建议增加或确认以下查询支撑：

- `download_logs (downloaded_at)` 时间过滤索引
- `download_logs (user_id, downloaded_at)` 个人趋势查询索引
- `download_logs (skill_id, downloaded_at)` Skill 级趋势查询索引

趋势聚合首版优先使用 PostgreSQL 按天聚合，理由：

1. 本轮目标是补齐真实趋势接口，不是建设复杂实时分析平台。
2. 查询窗口为近 30~90 天，量级可控。
3. 口径统一，便于与审计和回放对齐。

---

## 8. 安全架构

### 8.1 角色权限矩阵（增量相关）

| 能力 | ADMIN | TEAM_LEAD | DEVELOPER | VIEWER | 未认证 |
|------|:-----:|:---------:|:---------:|:------:|:-----:|
| 查看公开 Skill 列表/详情 | ✅ | ✅ | ✅ | ✅ | ✅ |
| 下载 Skill 包 | ✅ | ✅ | ✅ | ❌ | ❌ |
| 查看个人趋势统计 | ✅ | ✅ | ✅ | ❌ | ❌ |
| 查看团队/全局趋势统计 | ✅ | ✅* | ❌ | ❌ | ❌ |
| 调用 `owner=me` | ✅ | ✅ | ✅ | ❌ | ❌ |
| 调用内部 `download-logs` 写入口 | ✅ | 受控 | 受控 | ❌ | ❌ |

\* `TEAM_LEAD` 仅限本团队范围

### 8.2 `owner=me` 安全设计

- 前端不得提交任意 owner 值伪造归属人。
- API 层统一将 `owner=me` 映射为“当前认证用户”。
- 日志中记录解析前参数与解析后内部 owner identity，便于审计。

### 8.3 内部受控写接口安全设计

`POST /api/v1/download-logs` 必须同时满足以下条件：

1. 不开放给匿名用户。
2. 不允许绕过现有下载权限模型制造伪事件。
3. 必须记录 `request_id`、调用主体、事件来源和写入结果。
4. 若鉴权失败或参数非法，不得产生任何副作用写入。

### 8.4 RBAC 越权 E2E 设计

关键越权场景至少覆盖以下 8 类：

1. `VIEWER` 试图下载 Skill。
2. `VIEWER` 试图调用 `owner=me`。
3. `DEVELOPER` 试图查看团队/全局趋势统计。
4. `TEAM_LEAD` 试图查看越出团队范围的统计。
5. 普通用户试图调用内部 `download-logs` 写入口。
6. 非管理员试图执行管理性操作。
7. 未认证请求访问受保护统计接口。
8. 所有失败请求均验证 401/403 正确性，且 `download_logs`、状态变更表无副作用。

---

## 9. 性能与前端分块架构

### 9.1 分块策略

| 页面/模块 | 策略 | 原因 |
|----------|------|------|
| Marketplace 首页 | 不打入图表与动画重依赖 | 首页访问频率最高，需保持轻量 |
| 统计页 `/stats` | 路由级懒加载 | 图表依赖集中在统计场景 |
| `DownloadTrendChart` | 组件级动态导入 | 避免详情页非首屏内容阻塞 |
| 动画效果 | 仅在需要的交互组件内导入 | 防止 `framer-motion` 全局入包 |

### 9.2 UI 兜底

所有懒加载区域必须提供：

- skeleton / spinner
- 空态说明
- 错误态重试

禁止出现“白屏等待图表 bundle 下载”的体验。

---

## 10. 部署与质量门禁架构

### 10.1 运行时部署拓扑

运行时主拓扑延续 Phase 1 基线：

```text
Nginx(optional)
  ├── SkillHub Web
  └── SkillHub API
        ├── PostgreSQL
        ├── Redis
        ├── MinIO
        └── Keycloak
```

### 10.2 质量门禁拓扑

新增质量门禁拓扑如下：

```text
GitHub Actions / Local CI
  ├── DOC-ICR Validator
  ├── CLI E2E Workflow
  │     ├── docker compose up
  │     ├── boot API
  │     └── run CLI commands
  └── RBAC E2E Workflow
        ├── prepare roles / tokens
        ├── hit protected endpoints
        └── assert no side effects
```

> 说明：`PRD v1.1` 中“在合并前发现 CLI 与服务端契约问题”的语义，在本架构中解释为“进入主干稳定分支/发布前必须通过对应门禁”，而非强制要求每个 feature PR 同步执行重型 E2E。轻量 PR 门禁与 Nightly / Release Gate 共同组成完整闭环。

### 10.3 门禁执行层级

| Gate | 执行时机 | 内容 | 量化阈值 |
|------|---------|------|---------|
| PR 基础门禁 | PR / 手工触发 | lint、build、UT/IT | exit code = 0 |
| Nightly Gate | 每日定时 | CLI E2E、RBAC 越权 E2E | CLI E2E <= 15 分钟；RBAC >= 8 场景 |
| Release Gate | 发布前 | DOC-ICR、CLI E2E、RBAC E2E 全量执行 | DOC-ICR 完整、CLI E2E 通过率 100%、RBAC 通过率 100% |

### 10.4 质量门禁与 SLO 对齐

| 项目 | 架构约束 |
|------|---------|
| 趋势 API | `days<=90` 时 P95 <= 500ms |
| CLI E2E | 主干近 20 次成功率 >= 95%，单次执行 <= 15 分钟 |
| RBAC E2E | >= 8 个关键场景，401/403 语义正确，失败场景无副作用 |
| DOC-ICR Gate | 缺失需求来源、实现范围、测试证据、偏差说明、结论任一项均判失败 |

这样设计的原因是：

- RBAC 越权和 CLI 真实链路验证成本较高，先放 Nightly / Release Gate 更稳妥。
- 等工作流稳定后，可再提升为 PR 必跑门禁。

---

## 11. 可观测性与审计

### 11.1 运行态观测

| 维度 | 设计 |
|------|------|
| 日志 | `structlog` 结构化 JSON，记录 `request_id/user_id/role/source` |
| 健康检查 | API `/health` 检查 PG/Redis/MinIO/Keycloak |
| 指标 | 趋势 API 延迟、`owner=me` 调用量、内部写接口调用量、E2E 成功率 |
| 追踪 | `X-Request-ID` 透传，内部写接口必须写入事件来源 |

### 11.2 质量证据归档

`SS-QA` 必须归档以下证据：

- CLI E2E 执行日志
- RBAC E2E 场景结果
- DOC-ICR 检查结果
- 失败场景的响应摘要与无副作用断言结果

---

## 12. 技术组件与子系统映射

| 技术组件 | 版本/形态 | 映射子系统 | 职责 |
|---------|-----------|-----------|------|
| FastAPI | 0.115+ | SS-API | 路由、中间件、依赖注入 |
| SQLAlchemy | 2.0+ | SS-API, SS-INFRA | ORM 与聚合查询 |
| PostgreSQL | 16 | SS-INFRA | 结构化事实与趋势聚合 |
| Redis | 7 | SS-INFRA | 排行、缓存、限流 |
| MinIO | RELEASE.2024-11-07 | SS-INFRA | 对象存储 |
| Keycloak | 24.0 | SS-AUTH | OIDC / RBAC |
| React | 19 | SS-WEB | UI 渲染 |
| Ant Design | 5.x | SS-WEB | 组件系统 |
| React Query | 5.x | SS-WEB | 服务端状态 |
| `recharts` / 图表库 | 2.13+ | SS-WEB | 趋势图，仅懒加载引入 |
| `framer-motion` | 11.x | SS-WEB | 动画，仅按需引入 |
| Click + Rich | 8.x / 13.x | SS-CLI | CLI 主框架 |
| pytest | 8.x | SS-QA, SS-CLI | CLI E2E / API 回归 |
| GitHub Actions | workflow | SS-QA | Nightly / Release Gate |

---

## 13. 架构决策记录（ADR）

### ADR-09：趋势统计首版使用 PostgreSQL 按天聚合

| 项目 | 内容 |
|------|------|
| 状态 | 已决定 |
| 背景 | `PRD v1.1` 要求补齐真实趋势 API，但当前未建设专门分析引擎 |
| 决策 | 首版 `GET /api/v1/stats/trends` 使用 PostgreSQL 对 `download_logs` 做按天聚合 |
| 理由 | 实现简单、口径统一、与审计一致、对近 30~90 天窗口足够 |
| 替代方案 | Redis 预聚合、独立时序/OLAP 存储 |
| 后果 | 极大规模统计场景下需评估预聚合或离线分析 |

### ADR-10：`download_logs` 新增内部受控 HTTP 写入口

| 项目 | 内容 |
|------|------|
| 状态 | 已决定 |
| 背景 | 写事件能力当前仅在 service 内部可用，不利于受控扩展和契约化 |
| 决策 | 引入内部受控 `POST /api/v1/download-logs`，不对匿名公共调用开放 |
| 理由 | 保持写入规则单一、便于扩展、可被审计与测试工作流消费 |
| 替代方案 | 继续保持纯内部函数调用 |
| 后果 | 需要明确内部调用身份模型和无副作用保护 |

### ADR-11：CLI E2E 与 RBAC E2E 先纳入 Nightly / Release Gate

| 项目 | 内容 |
|------|------|
| 状态 | 已决定 |
| 背景 | `PRD v1.1` 要求补强真实链路和越权验证，但这些测试执行成本高于常规单测 |
| 决策 | 首阶段纳入 Nightly 与 Release Gate 强制执行，待稳定后再评估是否升为 PR 必跑 |
| 理由 | 平衡稳定性、反馈速度和执行成本 |
| 替代方案 | 直接作为每次 PR 的阻塞门禁 |
| 后果 | 需要明确发布前强制检查，防止长期只在 Nightly 暴露问题 |

---

## 14. 与 PRD v1.1 的追溯矩阵

### 14.1 v1.1 增量视图

| PRD 项 | DR/NFR | 子系统 | 主要设计响应 |
|--------|--------|--------|-------------|
| PRD-1.1-001 | US-702A | SS-API, SS-WEB, SS-INFRA | 趋势 API、按天聚合、统计页真实接入 |
| PRD-1.1-002 | US-702B | SS-API, SS-WEB, SS-AUTH | `owner=me`、JWT 用户解析、个人仪表盘最小范围 |
| PRD-1.1-006 | US-701A | SS-API, SS-INFRA, SS-AUTH | 内部受控写入口、认证约束、审计字段 |
| PRD-1.1-003 | NFR-ICR-001 | SS-QA | Gate 7 文档完整性校验、DOC-ICR 模板化 |
| PRD-1.1-004 | NFR-PERF-001 | SS-WEB | 路由懒加载、图表/动画分块、UI 兜底 |
| PRD-1.1-005 | NFR-TEST-001 | SS-QA, SS-CLI, SS-INFRA, SS-API | 真实链路 E2E、Compose 测试栈、日志归档 |
| PRD-1.1-007 | NFR-SEC-001 | SS-QA, SS-AUTH, SS-API | RBAC 越权场景、401/403 断言、无副作用校验 |

### 14.2 基线与增量并存说明

本版仅高亮 `v1.1` 新增/强化的整改项；Phase 1 基线能力仍继续沿用 `US-101~US-702` 的既有架构设计，不在此表重复展开。

---

## 15. 结论

`V1.1` 架构设计保持了 SkillHub Phase 1 基线的稳定性，同时将 `PRD v1.1` 的整改要求提升为明确的系统设计响应。其核心变化不是“多做几个接口”，而是把真实统计、个人视角、内部受控写接口和质量门禁统一纳入同一套可追溯架构边界中。

该架构修订完成后，SkillHub 将具备以下能力：

1. 统计页和个人仪表盘具备真实数据来源。
2. 下载事件写入具备显式受控契约。
3. DOC-ICR、CLI E2E、RBAC E2E 成为正式架构能力而非临时流程。
4. 前端性能优化与安全验证具备明确设计归属和演进路径。
