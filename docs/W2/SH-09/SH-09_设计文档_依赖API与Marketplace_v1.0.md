# SH-09 设计文档 — DS 快照 + 依赖 / Marketplace API + 下载统计

| 文档版本 | 日期 | 状态 |
|---------|------|------|
| v1.0 | 2026-03-22 | 草案 |

**任务包**: SH-09 — 依赖 / marketplace API + 下载统计  
**覆盖 DR**: US-352（级联安装）、US-501（marketplace.json）、US-701（下载事件）  
**涉及子系统**: SS-API、SS-DEP、SS-INFRA  
**前置任务**: SH-05（Skill/Version 数据与 API）、SH-08（`DependencyResolver` 与领域异常）

---

## 第一部分：DS 快照

### 1.1 变更影响分析

| 维度 | 说明 |
|------|------|
| **正向** | 在已有 ORM（`skills` / `skill_versions` / `skill_dependencies`）、`DownloadLog`、`DependencyResolver` 之上新增 HTTP 暴露、DB 注册表适配、Redis 排行与缓存。 |
| **反向** | `SkillService.publish_version` 等写路径需在成功提交后触发 **marketplace 缓存失效**；下载路径（SH-06/CLI 后续）需调用 **下载日志** 统一入口。 |
| **风险** | DB 写入与 `ZINCRBY` 非同一事务；采用 **先写 `download_logs` 再 Redis**，Redis 失败可记录指标/日志，不阻塞 HTTP 200（策略见 §3.4）。 |

### 1.2 新增 / 强化的 DS 项

#### DS-API-011：Resolve API（拓扑安装列表）

| 属性 | 值 |
|------|---|
| **子系统** | SS-API |
| **覆盖 DR** | US-352 |
| **验证** | UT + IT |
| **依赖** | SH-08 `DependencyResolver`，`db_registry` 提供的 registry lookup |

**职责**：`POST /api/v1/resolve`，请求体 `{ "skill": str, "version": str }`，返回按拓扑排序的安装计划（与 SH-08 单测 fixture 一致）。领域错误映射为 422（不可解、环、缺版本等，错误码与 OpenAPI 对齐）。

**文件**：`api/v1/resolve.py`，`schemas/resolve.py`，`services/resolve_service.py`

---

#### DS-API-012：依赖树端点

| 属性 | 值 |
|------|---|
| **子系统** | SS-API / SS-DEP |
| **覆盖 DR** | US-352 |
| **验证** | UT + IT |

**职责**：`GET /api/v1/skills/{name}/deps`，以 **嵌套 dict** 表示从指定 Skill 的**默认解析版本**（或 query `?version=`）出发的直接/传递依赖树；叶子为 `{ "name", "version" }`，中间节点含 `children`。

**文件**：`api/v1/resolve.py`（或拆 `deps.py`，本任务建议与 resolve 同路由模块减少碎片）

---

#### DS-API-013：反向依赖端点

| 属性 | 值 |
|------|---|
| **子系统** | SS-API / SS-DEP |
| **覆盖 DR** | US-352（可发现性） |
| **验证** | UT + IT |

**职责**：`GET /api/v1/skills/{name}/rdeps`，返回 **依赖本 Skill** 的其他 Skill 列表（`[{ "name", "version_constraint" | "resolved_version" }]`，具体字段以 DTO 为准）。

**实现要点**：仓储层反向查询 `skill_dependencies` → `skills`，避免 N+1。

---

#### DS-API-014：`marketplace.json` 端点

| 属性 | 值 |
|------|---|
| **子系统** | SS-API |
| **覆盖 DR** | US-501 |
| **验证** | IT + JSON Schema / 契约测试 |

**职责**：`GET /api/v1/marketplace.json`，聚合全库（或公开范围）Skill 元数据，**与 Anthropic 客户端期望的 marketplace 文档结构兼容**（顶层键与 `skills[]` 条目字段以仓库内 JSON Schema 或 golden file 锁定）。

**文件**：`api/v1/marketplace.py`，`schemas/marketplace.py`，`services/marketplace_service.py`

---

#### DS-API-015：热门统计端点

| 属性 | 值 |
|------|---|
| **子系统** | SS-API |
| **覆盖 DR** | US-701 |
| **验证** | UT + IT |

**职责**：`GET /api/v1/stats/top?limit=20`（`limit` 默认 20，上限例如 100），从 Redis ZSET **`skillhub:downloads`** 按分数降序取 Top N，并可选联表补全 `display_name` / `latest_version`。

**文件**：`api/v1/stats.py`，`services/stats_service.py`

---

#### DS-INFRA-008：下载事件记录器

| 属性 | 值 |
|------|---|
| **子系统** | SS-INFRA |
| **覆盖 DR** | US-701 |
| **验证** | UT + IT |

**职责**：

- 向 `download_logs` 写入：`skill_id`、`version_id`（可空）、`version`（冗余字符串）、`agent_type`、`ip_hash`（**SHA256(salt + ip)**，salt 来自配置）、`downloaded_at`。
- 同步 **`ZINCRBY skillhub:downloads <skill_name> 1`**（member 为 skill **name**，与排行榜 API 一致）。

**触发点**：包下载 API（若已在 SH-05/06 预留）或本任务提供 `StatsService.log_download(...)` 供统一调用。

---

#### DS-INFRA-009：Marketplace Redis 缓存

| 属性 | 值 |
|------|---|
| **子系统** | SS-INFRA |
| **覆盖 DR** | US-501 |
| **验证** | IT |

**职责**：

- Key 建议：`skillhub:marketplace:v1`（或带环境前缀），**TTL = 600s（10 分钟）**。
- **失效**：Skill 创建/更新、版本发布、依赖变更等写操作成功后 **`DEL`** 该 key（或在 `MarketplaceService` 内封装 `invalidate()` 由 `SkillService` 调用）。

---

### 1.3 DS → DR 追溯矩阵

| DS ID | 标题 | SS | DR |
|-------|------|-----|-----|
| DS-API-011 | Resolve API | SS-API | US-352 |
| DS-API-012 | 依赖树 | SS-API, SS-DEP | US-352 |
| DS-API-013 | 反向依赖 | SS-API, SS-DEP | US-352 |
| DS-API-014 | marketplace.json | SS-API | US-501 |
| DS-API-015 | stats/top | SS-API | US-701 |
| DS-INFRA-008 | 下载日志 + ZINCRBY | SS-INFRA | US-701 |
| DS-INFRA-009 | Marketplace 缓存 | SS-INFRA | US-501 |

---

## 第二部分：模块详细设计

### 2.1 分层与目录

```
skillhub/src/skillhub/
├── api/v1/
│   ├── resolve.py          # DS-API-011~013
│   ├── marketplace.py      # DS-API-014
│   └── stats.py            # DS-API-015
├── schemas/
│   ├── resolve.py          # ResolveRequest, InstallPlanItem, DepTreeNode, RDepItem
│   └── marketplace.py      # MarketplaceDocument, MarketplaceSkill（或与 JSON 对齐的扁平模型）
├── services/
│   ├── resolve_service.py  # 编排：repo + DependencyResolver
│   ├── marketplace_service.py
│   └── stats_service.py    # 排行榜读取 + log_download
└── dep/infrastructure/
    └── db_registry.py      # DB-backed RegistryReader → async lookup(name)
```

**依赖方向**：`api/v1/*` → `services/*` → `repositories/skill_repo.py`（扩展只读查询） / `dep/*` / Redis 客户端。

### 2.2 `db_registry.py`（RegistryReader）

- 实现 SH-08 所需的 **`lookup(name) -> list[{version, dependencies}]`**：查询该 skill 所有已发布版本及每版本的 `skill_dependencies`（`optional`、`version_constraint`）。
- 与 `ResolveService` 协作：对根 `(skill, version)` 校验存在后，将 resolver 的逐步展开委托给 `DependencyResolver`（复用 SH-08 算法与异常）。

### 2.3 `ResolveService`

- `resolve(skill, version) -> list[ResolvedDependency]`：构建 resolver、注入边、调用 `resolve()`。
- `dependency_tree(skill, version | None)`：在解析结果或 BFS 上构造嵌套 dict。
- `reverse_dependencies(skill_name)`：调用 repo 方法返回扁平列表。

### 2.4 `MarketplaceService`

- `build_document() -> dict`：聚合查询所有（或过滤 `public`）skills + latest version + 摘要字段；**不**在路由内手写大段 dict。
- `get_json_cached()`：`GET` 先读 Redis；miss 则 `build_document()`、`SETEX`、返回。

### 2.5 `StatsService`

- `record_download(skill_name, request_meta)`：解析 `skill_id`/`version_id`，写 `DownloadLog`，`ZINCRBY`。
- `top_downloads(limit)`：`ZREVRANGE skillhub:downloads 0 limit-1 WITHSCORES`，映射为响应 DTO。

### 2.6 路由注册

在 `main.py` 中 `include_router` 上述三个 router，前缀 `/api/v1`；为 `ResolutionError` 等新增 `exception_handler`（若尚未覆盖）。

---

## 第三部分：接口规范（摘要）

### 3.1 `POST /api/v1/resolve`

| 项 | 说明 |
|----|------|
| **Body** | `{ "skill": string, "version": string }` |
| **200** | `{ "plan": [ { "name", "version", "optional": bool } ] }`（拓扑序，根在后或在前需在 OpenAPI 固定，建议**依赖在前、根在后**符合安装顺序） |
| **404** | Skill 或版本不存在 |
| **422** | 不可解析、版本冲突、环 |

### 3.2 `GET /api/v1/skills/{name}/deps`

| 项 | 说明 |
|----|------|
| **Query** | `version` 可选；缺省用 `skills.latest_version` |
| **200** | 嵌套对象树（JSON object） |
| **404** | Skill/版本不存在 |

### 3.3 `GET /api/v1/skills/{name}/rdeps`

| 项 | 说明 |
|----|------|
| **200** | `{ "items": [ ... ] }` |
| **404** | Skill 不存在 |

### 3.4 `GET /api/v1/marketplace.json`

| 项 | 说明 |
|----|------|
| **200** | `application/json`，**Anthropic 兼容**结构 |
| **Header** | 可设短 `Cache-Control` 与 Redis TTL 一致（可选） |

### 3.5 `GET /api/v1/stats/top`

| 项 | 说明 |
|----|------|
| **Query** | `limit` 默认 20，最大 100 |
| **200** | `{ "items": [ { "name", "score", ... } ] }` |

### 3.6 下载与双写策略

1. 插入 `download_logs`（主事实来源）。  
2. `ZINCRBY`；若 Redis 不可用，返回仍成功时记录 `warning` 日志与指标，**后台不重试则接受短期排行偏差**（MVP）；若要求强一致，可改为事务外消息队列（非本任务范围）。

### 3.7 `agent_type` / `ip_hash`

- `agent_type`：来自约定请求头（如 `X-SkillHub-Agent`）或 User-Agent 映射表，**OpenAPI 描述默认值 `cli`**。  
- `ip_hash`：禁止存明文 IP。

---

## 第四部分：测试设计

| 类型 | 场景 |
|------|------|
| **UT** | `db_registry` 对单 skill 多版本、多依赖的 lookup 结果；`ResolveService.resolve` 与 SH-08 fixture 顺序一致；`MarketplaceService.build_document` 字段完备；`StatsService.top_downloads` 解析 ZSET 结果。 |
| **IT** | `POST /resolve` 端到端；`GET /deps` / `rdeps`；`GET /marketplace.json` 通过 JSON Schema 或 golden file；下载后 DB 有行且 ZSET 分数增加；**发布新版本后** `DEL` 缓存，再次 `GET marketplace.json` 可见新数据。 |
| **契约** | marketplace.json 与 Anthropic schema 对齐（版本化 schema 文件建议放在 `skillhub/tests/fixtures/`）。 |

---

## 第五部分：开发计划

| 顺序 | 工作项 | 产出 |
|------|--------|------|
| 1 | 扩展 `skill_repo` 反向依赖、版本列表、marketplace 聚合查询 | 只读方法 |
| 2 | 实现 `db_registry.py` + 单测 | lookup 与 SH-08 对接 |
| 3 | `resolve_service.py` + `schemas/resolve.py` + `api/v1/resolve.py` | DS-API-011~013 |
| 4 | Redis 封装（若尚无）：连接、TTL、`ZINCRBY`/`ZREVRANGE`/`DEL` | 配置项 |
| 5 | `stats_service.py` + `download_logs` 写入 + `api/v1/stats.py` | DS-API-015、DS-INFRA-008 |
| 6 | `marketplace_service.py` + `schemas/marketplace.py` + 缓存 + `api/v1/marketplace.py` | DS-API-014、DS-INFRA-009 |
| 7 | `SkillService` 写路径挂接 `invalidate_marketplace_cache()` | 失效闭环 |
| 8 | IT + schema 校验 + OpenAPI 更新 | 验收 |

---

## 第六部分：验收检查清单（与 SH-09 Task Board 对齐）

- [ ] `POST /api/v1/resolve` 拓扑列表正确  
- [ ] `GET .../deps` 树形 JSON  
- [ ] `GET .../rdeps` 列表  
- [ ] `GET /api/v1/marketplace.json` Anthropic 兼容 + 缓存 10min + 变更失效  
- [ ] `download_logs` 写入 + `ZINCRBY skillhub:downloads`  
- [ ] `GET /api/v1/stats/top?limit=20`  

---

**文档结束**
