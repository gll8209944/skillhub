# SH-09 联调运行手册 — 依赖 API 与 Marketplace

## 1. 前置条件

### 1.1 Docker Compose 服务状态检查

```bash
docker compose -f skillhub/infra/docker-compose.yml ps
docker compose -f skillhub/infra/docker-compose.yml up -d
```

解析与 Marketplace 依赖 **PostgreSQL** 中的 Skill / Version / 依赖元数据；下载统计依赖 DB + **Redis**（缓存）。建议：

```bash
cd skillhub && uv run alembic upgrade head
```

### 1.2 后端启动命令

```bash
cd skillhub && uv run uvicorn skillhub.main:app --reload --port 8000
```

### 1.3 环境变量要求

与 SH-05 / SH-06 相同：`SKILLHUB_DATABASE_URL`、`SKILLHUB_REDIS_URL` 等。MinIO 不直接参与本组只读 API，但发布带依赖的包仍需 SH-05/06 环境。

---

## 2. API 端点清单

| # | 方法 | 路径 | 说明 | 认证 |
|---|------|------|------|------|
| 1 | POST | `/api/v1/resolve` | 解析某 Skill 精确版本的安装顺序 | 否（MVP） |
| 2 | GET | `/api/v1/skills/{name}/deps` | 依赖树（**必填**查询参数 `version`） | 否（MVP） |
| 3 | GET | `/api/v1/skills/{name}/rdeps` | 反向依赖（依赖当前 Skill 的其它 Skill 列表） | 否（MVP） |
| 4 | GET | `/api/v1/marketplace.json` | Marketplace 索引 JSON | 否（MVP） |
| 5 | GET | `/api/v1/stats/top` | 下载榜（`limit` 默认 20，最大 100） | 否（MVP） |

**`POST /api/v1/resolve` 请求体（JSON）：**

```json
{ "skill": "my-app", "version": "1.0.0" }
```

---

## 3. 逐步测试命令

### 3.1 准备：发布带依赖的包

以下示例：先发布基础库，再发布依赖它的应用（`skill.json` 内 `dependencies`）。

```bash
# 1) 创建 base-lib
curl -sS -X POST http://localhost:8000/api/v1/skills \
  -H "Content-Type: application/json" \
  -d '{"name":"base-lib"}'

tmpdir=$(mktemp -d)
printf '%s\n' '{"name":"base-lib","version":"1.0.0"}' > "$tmpdir/skill.json"
tar -C "$tmpdir" -czf /tmp/base-lib-1.0.0.tar.gz skill.json
curl -sS -X POST http://localhost:8000/api/v1/skills/base-lib/versions \
  -F "file=@/tmp/base-lib-1.0.0.tar.gz;type=application/gzip"

# 2) 创建 my-app 并声明依赖
curl -sS -X POST http://localhost:8000/api/v1/skills \
  -H "Content-Type: application/json" \
  -d '{"name":"my-app"}'

printf '%s\n' '{"name":"my-app","version":"1.0.0","dependencies":[{"name":"base-lib","version":">=1.0.0"}]}' > "$tmpdir/skill.json"
tar -C "$tmpdir" -czf /tmp/my-app-1.0.0.tar.gz skill.json
curl -sS -X POST http://localhost:8000/api/v1/skills/my-app/versions \
  -F "file=@/tmp/my-app-1.0.0.tar.gz;type=application/gzip"
```

### 3.2 解析安装顺序

```bash
curl -sS -X POST http://localhost:8000/api/v1/resolve \
  -H "Content-Type: application/json" \
  -d '{"skill":"my-app","version":"1.0.0"}'
```

**预期响应：** `200`，JSON 含 `install_order`（数组，每项 `name`/`version`/`optional`）及 `total`；`base-lib` 应排在 `my-app` 之前。

### 3.3 依赖树

```bash
curl -sS "http://localhost:8000/api/v1/skills/my-app/deps?version=1.0.0"
```

**预期响应：** `200`，`tree` 为嵌套对象，含 `name`、`version`、`dependencies`、`optional_dependencies` 等字段。

### 3.4 反向依赖

```bash
curl -sS "http://localhost:8000/api/v1/skills/base-lib/rdeps"
```

**预期响应：** `200`，`skill` 为 `base-lib`，`dependents` 中含 `my-app`。

### 3.5 Marketplace 索引

```bash
curl -sS "http://localhost:8000/api/v1/marketplace.json"
```

**预期响应：** `200`，含 `schema_version`、`skills` 列表（条目结构以 `MarketplaceResponse` 为准）。

### 3.6 下载榜

```bash
curl -sS "http://localhost:8000/api/v1/stats/top?limit=20"
```

**预期响应：** `200`，`items` 为排行榜条目列表，`limit` 与请求一致。

### 3.7 负向用例（可选）

```bash
curl -sS -X POST http://localhost:8000/api/v1/resolve \
  -H "Content-Type: application/json" \
  -d '{"skill":"nonexistent-skill","version":"1.0.0"}'
```

**预期：** **404**，`error.code` 为 `MISSING_DEPENDENCY`（或实现等价错误）。

---

## 4. 单元测试执行

```bash
cd skillhub && uv run pytest tests/unit/test_resolve_service.py tests/unit/test_marketplace_service.py tests/unit/test_stats_service.py -v
```

---

## 5. 集成测试执行

```bash
cd skillhub && uv run pytest tests/integration/test_resolve_api.py -v
```

---

## 6. 已知限制

- `GET /deps` 的 `version` 为**必填**查询参数，须为已发布的确切版本号。
- 解析失败时可能返回 **404**（缺失依赖）、**409**（约束冲突）、**422**（环依赖）等，详见全局异常处理器。
- Marketplace / Stats 的内容依赖已发布数据与下载计数；空库下联调结果为空列表属预期。
- MVP 无 JWT 强制；生产环境应对写操作与敏感统计接口单独加鉴权策略。
