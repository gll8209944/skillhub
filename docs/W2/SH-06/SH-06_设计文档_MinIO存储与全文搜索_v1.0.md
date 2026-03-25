# SH-06 设计文档 — MinIO 存储 + 全文搜索（DS 快照 + 详细设计）

| 文档版本 | 日期 | 状态 |
|---------|------|------|
| v1.0 | 2026-03-22 | 草案 |

**任务包**: SH-06 — MinIO 存储 + 全文搜索  
**覆盖 DR**: US-201（全文搜索）, US-103（包格式 / 受控下载）  
**涉及子系统**: SS-API, SS-INFRA  
**前置依赖**: SH-03（`search_vector` + GIN、DDL）、SH-05（MinIO 上传、`s3_key`、CRUD/版本 API 基线）

---

## 1. 变更影响与追溯

### 1.1 DR → DS 映射

| DR | 本任务 DS | 说明 |
|----|-----------|------|
| US-201 | DS-API-008, DS-INFRA-007 | 列表/搜索 API + Redis 结果缓存 |
| US-103 | DS-API-009 | presigned 下载与 `download_count` 与对象字节一致性 |

### 1.2 影响范围摘要

- **扩展** SH-05 已有路由与服务：在 `skills.py` 增加集合查询；在 `versions.py` 增加下载；在 `skill_repo` / `skill_service` 增加搜索与下载编排。
- **新增** `core/cache.py`：Redis 搜索缓存适配器（可选降级）。
- **复用** `core/storage.py`：`get_download_url(s3_key)`（SH-05 已预留）与既有 key 约定 `skills/{name}/{version}/...`。

---

## 2. 新增 DS 项定义

### DS-API-008: 搜索 / 列表 API（分页、过滤、排序）

| 属性 | 值 |
|------|---|
| **子系统** | SS-API |
| **覆盖 DR** | US-201 |
| **批次** | W2 |
| **验证方式** | UT + IT |
| **依赖 DS** | DS-API-002（ORM + `search_vector`）, DS-API-007（Repository 扩展）, DS-INFRA-007（可选缓存） |

**职责**：

- `GET /api/v1/skills` — 分页列表，查询参数：
  - `q`：全文关键词（映射 PostgreSQL `tsquery` / `plainto_tsquery`，与 `skills.search_vector` + GIN 对齐）
  - `tags`：逗号分隔或多值，**数组包含**过滤（`skill_tags` 关联）
  - `sort`：`downloads` \| `updated` \| `name` \| `relevance`（默认 `downloads`）
  - `order`：`asc` \| `desc`（默认与字段语义一致，如 `downloads` 默认 `desc`）
  - `page`（默认 1）、`size`（默认 20，上限建议 100）
- 响应体：`PaginatedSkillsResponse`（`items: SkillSummaryResponse[]`, `total`, `page`, `size`）
- **路由顺序**：在 FastAPI 中须将 `GET /skills` **先于** `GET /skills/{name:path}` 注册，避免 `{name:path}` 吞掉 `skills` 字面量。

**文件映射**：

```
skillhub/src/skillhub/api/v1/skills.py      ← 新增 list/search 端点
skillhub/src/skillhub/schemas/skill.py       ← SearchParams, PaginatedSkillsResponse
```

---

### DS-API-009: 版本包下载端点（presigned URL + 计数）

| 属性 | 值 |
|------|---|
| **子系统** | SS-API |
| **覆盖 DR** | US-103 |
| **批次** | W2 |
| **验证方式** | UT + IT |
| **依赖 DS** | DS-INFRA-006（`StorageAdapter.get_download_url`）, DS-API-007（按 name+version 查 `s3_key`） |

**职责**：

- `GET /api/v1/skills/{name}/versions/{version}/download`
- 行为：
  1. 校验 Skill 与版本存在；否则 **404**
  2. 读取 `skill_versions.s3_key`，调用存储适配器生成 **presigned GET URL**（短 TTL，如 300s，与配置一致）
  3. **递增** `skills.download_count`（单次成功签发 URL 计 1；并发下允许 **最终一致**，须在实现与测试中固定策略：单事务 `UPDATE ... SET download_count = download_count + 1` 或等价）
  4. 响应 JSON：`DownloadVersionResponse`（`url`, `expires_in_seconds`，可选 `skill_name`, `version`）

**文件映射**：

```
skillhub/src/skillhub/api/v1/versions.py     ← 新增 download 端点
skillhub/src/skillhub/schemas/version.py     ← 或 skill.py：DownloadVersionResponse（择一与 SH-05 风格统一）
skillhub/src/skillhub/services/skill_service.py
skillhub/src/skillhub/repositories/skill_repo.py
```

---

### DS-INFRA-007: Redis 搜索缓存适配器

| 属性 | 值 |
|------|---|
| **子系统** | SS-INFRA |
| **覆盖 DR** | US-201 |
| **批次** | W2 |
| **验证方式** | UT（mock Redis）+ IT（可选真实 Redis） |
| **依赖** | 运行环境 Redis URL；无 Redis 时**降级直连 DB**（行为固定、可测） |

**职责**：

- TTL **300s（5 分钟）**
- **缓存键**须编码全部查询维度，避免错误命中，建议规范：

  `skillhub:search:v1:{sha256(normalized_json)}`

  其中 normalized 对象至少包含：`q`, `tags`（排序后的列表）, `sort`, `order`, `page`, `size`

- 值：序列化后的 `PaginatedSkillsResponse`（JSON）或与 ORM 无关的 dict
- API：`get(key) -> bytes | None`, `setex(key, ttl, value)`；连接失败 → 跳过缓存

**文件映射**：

```
skillhub/src/skillhub/core/cache.py          ← 新建 SearchCacheAdapter（或通用 RedisCache + 搜索专用 key 构建）
skillhub/src/skillhub/config.py              ← 可选：REDIS_URL、CACHE_TTL_SECONDS
skillhub/src/skillhub/api/deps.py            ← 可选：get_search_cache Depends
```

---

## 3. DS → DR 追溯矩阵

| DS ID | 标题 | SS | DR | 验证 |
|-------|------|----|----|------|
| DS-API-008 | 搜索/列表 API | SS-API | US-201 | UT+IT |
| DS-API-009 | 下载 presigned + 计数 | SS-API | US-103 | UT+IT |
| DS-INFRA-007 | Redis 搜索缓存 | SS-INFRA | US-201 | UT+IT |

---

## 4. 模块详细设计

### 4.1 分层与调用链

```
GET /skills  → SkillService.search_skills(params)
              → SearchCacheAdapter.get/setex（可选）
              → SkillRepository.search_skills(...)  # tsvector + tags + sort + limit/offset

GET .../download → SkillService.download_version(name, version)
                 → SkillRepository.get_version_s3_key(...)
                 → StorageAdapter.get_download_url(s3_key)
                 → SkillRepository.increment_download_count(skill_id)  # 或 Service 内同一事务
```

### 4.2 `repositories/skill_repo.py` — `search_skills`

- 输入：`SearchParams`（或显式参数元组）
- SQL 要点：
  - 无 `q`：不按 `search_vector` 过滤；有 `q`：`search_vector @@ plainto_tsquery('simple', :q)`（或项目统一字典配置）
  - `tags`：`EXISTS` 子查询或 `skill_tags` join + `HAVING count(distinct tag) = :n`（按「全部包含」语义）
  - `sort=relevance`：仅当 `q` 非空时有效，使用 `ts_rank(search_vector, query)` 降序，次要键 `download_count desc` / `updated_at desc` 可配置
  - 其他 sort：`download_count`, `updated_at`, `name` + `order`
- 输出：`(list[SkillSummary 行映射], total_count)` 供组装分页

### 4.3 `services/skill_service.py`

- `search_skills(params)`：规范化 tags → 构建缓存 key → try cache → repo → set cache → 返回 `PaginatedSkillsResponse`
- `download_version(name, version)`：存在性检查 → presigned URL → 递增计数 → 返回 DTO

### 4.4 `schemas/skill.py` 增补（与 DS-API-008 对齐）

- `SearchParams`：可用 FastAPI `Depends` + `Query` 组装，或独立 BaseModel 供测试
- `PaginatedSkillsResponse`：`items`, `total`, `page`, `size`

### 4.5 `search_vector` 维护

- **前提**：SH-03 已定义列与 GIN；若迁移含触发器则 INSERT/UPDATE `skills` 时自动刷新
- SH-06 **不重复造轮子**：若触发器未落地，本任务需 **补 Alembic 迁移**（触发器 + `UPDATE` 回填），并在本文档验收项中勾选

---

## 5. 接口规范（节选）

### 5.1 GET /api/v1/skills — 列表 / 搜索 / 过滤 / 排序

**DS 映射**: DS-API-008, DS-INFRA-007

**请求示例**：

```http
GET /api/v1/skills?q=review&tags=code-review,automation&sort=relevance&order=desc&page=1&size=20 HTTP/1.1
```

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| q | string | 空 | 全文检索关键词 |
| tags | string | 空 | 逗号分隔；全部标签需同时满足（AND） |
| sort | enum | downloads | downloads \| updated \| name \| relevance |
| order | enum | desc* | asc \| desc（*name 默认 asc 可在实现中固定并文档化） |
| page | int | 1 | ≥1 |
| size | int | 20 | 1–100 |

**响应 200**：

```json
{
  "items": [
    {
      "name": "code-reviewer",
      "namespace": "default",
      "display_name": "Code Reviewer",
      "description": "...",
      "category": "general",
      "latest_version": "1.1.0",
      "download_count": 42,
      "tags": ["code-review", "automation"],
      "created_at": "2026-03-22T12:00:00Z",
      "updated_at": "2026-03-22T14:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "size": 20
}
```

**错误**：

| 状态码 | 场景 |
|--------|------|
| 422 | page/size/sort/order 非法 |
| 400 | `sort=relevance` 但 `q` 为空（可选：降级为 `updated` 或返回 400，须固定一种） |

---

### 5.2 GET /api/v1/skills/{name}/versions/{version}/download

**DS 映射**: DS-API-009, DS-INFRA-006

**请求示例**：

```http
GET /api/v1/skills/code-reviewer/versions/1.1.0/download HTTP/1.1
```

**响应 200**：

```json
{
  "skill_name": "code-reviewer",
  "version": "1.1.0",
  "url": "https://minio.example/presigned...",
  "expires_in_seconds": 300
}
```

**错误**：

| 状态码 | 场景 |
|--------|------|
| 404 | Skill 或版本不存在 |
| 503 | MinIO 不可用（可选，视全局错误处理而定） |

---

## 6. 测试设计

### 6.1 单元测试（UT）

| ID | 场景 | 断言要点 |
|----|------|----------|
| UT-S06-01 | `search_skills` 无 q | 返回分页列表，SQL 不含 ts 条件 |
| UT-S06-02 | `search_skills` 有 q | 使用 `search_vector`，relevance 排序调用 `ts_rank` |
| UT-S06-03 | tags AND | 仅含全部指定 tag 的 skill |
| UT-S06-04 | 分页边界 | `page=2,size=10` 与 `total` 一致 |
| UT-S06-05 | Cache hit | 相同参数第二次不调用 repo（mock） |
| UT-S06-06 | Redis 不可用 | 降级仍返回正确 DB 结果 |
| UT-S06-07 | `download_version` | 调用 `get_download_url`，`increment_download_count` 一次 |
| UT-S06-08 | 下载不存在版本 | 404，不递增计数 |

**建议文件**：`tests/unit/test_skill_service.py`, `tests/unit/test_skill_repo.py`, `tests/unit/test_cache.py`（新建）

### 6.2 集成测试（IT）

| ID | 场景 | 断言要点 |
|----|------|----------|
| IT-S06-01 | E2E 列表 + q | 种子数据下关键词命中顺序符合 relevance |
| IT-S06-02 | tags + 分页 | 与 UT 一致，真实 PG |
| IT-S06-03 | presigned URL | HEAD/GET MinIO（或 mock 容器）可访问对象 |
| IT-S06-04 | download_count | 连续两次 download API 后计数 +2（单进程） |
| IT-S06-05 | Redis IT | 若 CI 起 Redis，验证 TTL 与 key 维度 |

**建议文件**：`tests/integration/test_skill_api.py` 扩展

---

## 7. 开发计划

| 阶段 | 内容 | 产出 / 验收 |
|------|------|-------------|
| P1 | Alembic / 触发器核对 | `search_vector` 随 skills 变更自动更新；否则补迁移 |
| P2 | Schema + Repo | `SearchParams`, `PaginatedSkillsResponse`；`search_skills` 单测绿 |
| P3 | Cache 适配器 + 配置 + deps | `core/cache.py`；无 Redis 降级 UT |
| P4 | Service | `search_skills` / `download_version` 编排 + UT |
| P5 | API | `GET /skills` 路由顺序；`GET .../download`；OpenAPI 更新 |
| P6 | IT + 手工验 | MinIO presigned 可下载；计数递增；缓存 TTL 5min |

**估算**：2–3 人日（含测试与联调）。

---

## 8. 验收检查清单（与 SH-06 任务板对齐）

- [ ] `GET /api/v1/skills` 支持 `q`, `tags`, `sort`, `order`, `page`, `size`
- [ ] 全文检索走 `search_vector` + GIN；`relevance` 与 `ts_rank` 一致
- [ ] `GET .../download` 返回 presigned URL，且 `download_count` 递增策略已文档化并实现
- [ ] Redis 缓存 TTL 300s，键包含 q+tags+sort+order+page+size
- [ ] Redis 不可用时行为固定为直连 DB
- [ ] UT / IT 覆盖上表核心用例

---

**文档结束**
