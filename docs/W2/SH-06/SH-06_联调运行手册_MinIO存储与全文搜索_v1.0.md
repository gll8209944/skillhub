# SH-06 联调运行手册 — MinIO 存储与全文搜索

## 1. 前置条件

### 1.1 Docker Compose 服务状态检查

```bash
docker compose -f skillhub/infra/docker-compose.yml ps
docker compose -f skillhub/infra/docker-compose.yml up -d
```

SH-06 强依赖：**PostgreSQL**（`tsvector` / GIN 检索）、**Redis**（缓存）、**MinIO**（包存储与预签名下载）。MinIO Console：`http://localhost:29001`。

后端启动后可用：

```bash
curl -s http://localhost:8000/api/v1/health | jq '.checks.minio'
```

### 1.2 后端启动命令

```bash
cd skillhub && uv run uvicorn skillhub.main:app --reload --port 8000
```

### 1.3 环境变量要求

除 SH-05 所列 `SKILLHUB_DATABASE_URL`、`SKILLHUB_REDIS_URL`、`SKILLHUB_MINIO_*` 外，全文搜索在 **PostgreSQL** 上效果最佳；若使用 SQLite（仅测试）则排序/相关性行为与生产不一致。

```bash
cd skillhub && uv run alembic upgrade head
```

---

## 2. API 端点清单

| # | 方法 | 路径 | 说明 | 认证 |
|---|------|------|------|------|
| 1 | GET | `/api/v1/skills` | 列表 + 搜索（查询参数见下） | 否（MVP） |
| 2 | GET | `/api/v1/skills/{name}/versions/{version}/download` | 返回预签名下载 URL（JSON：`download_url`） | 否（MVP） |

**`GET /api/v1/skills` 查询参数：**

| 参数 | 说明 | 示例 |
|------|------|------|
| `q` | 关键词（全文/匹配策略由实现决定） | `q=robot` |
| `tags` | 逗号分隔 | `tags=cli,automation` |
| `sort` | `downloads` \| `updated` \| `name` \| `relevance` | `sort=relevance` |
| `order` | 排序方向 | `order=desc`（默认） |
| `page` | 页码，≥1 | `page=1` |
| `size` | 每页条数，1–100 | `size=20` |

---

## 3. 逐步测试命令

### 3.1 准备数据（沿用 SH-05：至少一个 Skill + 已发布版本）

若尚无数据，请先按 [SH-05 联调运行手册](../SH-05/SH-05_联调运行手册_Skill_CRUD与版本管理_v1.0.md) 创建并发布一个版本。

### 3.2 列表与搜索

```bash
# 默认排序（downloads）
curl -sS "http://localhost:8000/api/v1/skills?page=1&size=20"

# 关键词 + 标签 + 按更新时间降序
curl -sS "http://localhost:8000/api/v1/skills?q=demo&tags=demo&sort=updated&order=desc&page=1&size=10"

# 按名称排序
curl -sS "http://localhost:8000/api/v1/skills?sort=name&order=asc"

# 相关性（通常需同时提供 q；无 q 时实现可能回退为其它排序）
curl -sS "http://localhost:8000/api/v1/skills?q=robot&sort=relevance&order=desc"
```

**预期响应：** `200`，JSON 含 `items`、`total`、`page`、`size`、`pages`。

### 3.3 获取预签名下载 URL

将 `demo-skill` / `1.0.0` 替换为实际存在的 Skill 与版本：

```bash
curl -sS "http://localhost:8000/api/v1/skills/demo-skill/versions/1.0.0/download"
```

**预期响应：** `200`，形如 `{"download_url":"https://..."}`。可用浏览器或 `curl -I` 验证该 URL（注意预签名过期时间）。

---

## 4. 单元测试执行

```bash
cd skillhub && uv run pytest tests/unit/test_cache.py -v
```

---

## 5. 集成测试执行

```bash
cd skillhub && uv run pytest tests/integration/test_search_api.py -v
```

---

## 6. 已知限制

- `sort=relevance` 的语义依赖 PostgreSQL 全文列；非 PG 环境下行为以仓库实现为准。
- 预签名 URL 受 MinIO 配置与对象是否存在影响；桶未初始化或对象缺失会表现为存储层错误。
- 列表接口可能使用 Redis 缓存；联调时若结果与 DB 短暂不一致，可检查 Redis 或等待 TTL。
