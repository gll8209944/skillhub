# SH-05 联调运行手册 — Skill CRUD 与版本管理

## 1. 前置条件

### 1.1 Docker Compose 服务状态检查

在项目根目录执行（路径相对于仓库根）：

```bash
docker compose -f skillhub/infra/docker-compose.yml ps
docker compose -f skillhub/infra/docker-compose.yml up -d
```

确认 PostgreSQL（`25432`）、Redis（`26379`）、MinIO（`29000`/`29001`）健康；Keycloak 对 SH-05 非硬性依赖，但建议一并拉起以便与后续任务一致。

可选聚合探活：

```bash
curl -s http://localhost:8000/api/v1/health | jq .
```

（需先启动后端，见下。）

### 1.2 后端启动命令

```bash
cd skillhub && uv run uvicorn skillhub.main:app --reload --port 8000
```

### 1.3 环境变量要求

配置通过 Pydantic Settings 读取，环境变量前缀为 `SKILLHUB_`（见 `skillhub/src/skillhub/config.py`）。联调默认值示例：

| 变量 | 默认值（未设置时） | 说明 |
|------|-------------------|------|
| `SKILLHUB_DATABASE_URL` | `postgresql+asyncpg://skillhub:skillhub@localhost:25432/skillhub` | 异步 PG 连接串 |
| `SKILLHUB_REDIS_URL` | `redis://localhost:26379/0` | 缓存（列表等会用到） |
| `SKILLHUB_MINIO_ENDPOINT` | `localhost:29000` | MinIO S3 API |
| `SKILLHUB_MINIO_ACCESS_KEY` / `SKILLHUB_MINIO_SECRET_KEY` | `minioadmin` / `minioadmin` | 与 compose 中一致时可不改 |
| `SKILLHUB_MINIO_BUCKET` | `skillhub-packages` | 启动时会尝试建桶 |

首次连真实数据库时请执行迁移：

```bash
cd skillhub && uv run alembic upgrade head
```

### 1.4 发布包格式

`POST .../versions` 要求 **multipart**，字段 `file` 为 **tar.gz**，归档内必须包含根路径或子目录下的 **`skill.json`**，且其中 `name`、`version` 为合法 semver（与 Skill 名称规则一致）。

---

## 2. API 端点清单

| # | 方法 | 路径 | 说明 | 认证 |
|---|------|------|------|------|
| 1 | POST | `/api/v1/skills` | 创建 Skill | 否（MVP） |
| 2 | GET | `/api/v1/skills/{name}` | Skill 详情（含版本列表摘要） | 否（MVP） |
| 3 | PATCH | `/api/v1/skills/{name}` | 更新描述 / 标签 | 否（MVP） |
| 4 | POST | `/api/v1/skills/{name}/versions` | 发布版本（multipart：`file` + 可选 `changelog`） | 否（MVP） |
| 5 | GET | `/api/v1/skills/{name}/versions/{version}` | 版本详情 | 否（MVP） |

说明：`{name}` 支持含 `/` 的命名（如 `acme/foo`），URL 需编码为 `acme%2Ffoo`。

---

## 3. 逐步测试命令

### 3.1 创建 Skill

```bash
curl -sS -X POST http://localhost:8000/api/v1/skills \
  -H "Content-Type: application/json" \
  -d '{"name":"demo-skill","display_name":"Demo","description":"SH-05 联调","tags":["demo","sh05"]}'
```

**预期响应：** `201`，JSON body 含 `name`、`latest_version`（新建为 `null`）等。

### 3.2 查询 Skill 详情

```bash
curl -sS http://localhost:8000/api/v1/skills/demo-skill
```

**预期响应：** `200`，`versions` 可为空数组。

### 3.3 更新 Skill（PATCH）

```bash
curl -sS -X PATCH http://localhost:8000/api/v1/skills/demo-skill \
  -H "Content-Type: application/json" \
  -d '{"description":"更新后的描述","tags":["demo","updated"]}'
```

**预期响应：** `200`，摘要字段与请求一致。

### 3.4 构造最小 tar.gz 并发布版本

```bash
tmpdir=$(mktemp -d)
printf '%s\n' '{"name":"demo-skill","version":"1.0.0","description":"pkg"}' > "$tmpdir/skill.json"
tar -C "$tmpdir" -czf /tmp/demo-skill-1.0.0.tar.gz skill.json

curl -sS -X POST http://localhost:8000/api/v1/skills/demo-skill/versions \
  -F "file=@/tmp/demo-skill-1.0.0.tar.gz;type=application/gzip" \
  -F "changelog=initial release"
```

**预期响应：** `201`，body 含 `version` 为 `1.0.0`；再次 `GET /api/v1/skills/demo-skill` 时 `latest_version` 应为 `1.0.0`。

### 3.5 查询版本详情

```bash
curl -sS http://localhost:8000/api/v1/skills/demo-skill/versions/1.0.0
```

**预期响应：** `200`，含 `version`、`changelog`、`checksum_sha256`、`file_size` 等。

### 3.6 负向用例（可选）

- 同名再 `POST /skills` → **409** `SKILL_ALREADY_EXISTS`
- 重复发布同一 `version` → **409** `VERSION_CONFLICT`
- 非法 tar 或非 `skill.json` → **400** `INVALID_PACKAGE` / 相关子码

---

## 4. 单元测试执行

```bash
cd skillhub && uv run pytest tests/unit/test_skill_service.py tests/unit/test_upload_validator.py tests/unit/test_storage.py -v
```

---

## 5. 集成测试执行

```bash
cd skillhub && uv run pytest tests/integration/test_skill_api.py -v
```

---

## 6. 已知限制

- MVP 路由未挂载 `Depends(get_current_user)`，联调阶段不按 JWT 鉴权。
- 上传单文件上限 **50MB**（服务端校验）。
- Skill `name` 须匹配 `^[a-z0-9_-]+(/[a-z0-9_-]+)?$`；`skill.json` 中 `name` 须与路径中的 Skill 名一致。
- 依赖真实 MinIO/PostgreSQL 时，需保证 compose 端口与 `SKILLHUB_*` 一致，且迁移已执行。
- 端口 8000 可能被 OrbStack 占用，建议改用 `--port 8088`。
- 路径含空格时 `.pth` 不生效，需手动 `PYTHONPATH=$PWD/src`。

---

## 7. 实际执行记录（2026-03-22）

### 7.1 环境

- Docker Compose: PostgreSQL(25432) ✅ | Redis(26379) ✅ | MinIO(29000) ✅ | Keycloak(28080) ⚠️
- uvicorn PID: 53092, 端口: 8088
- 启动命令: `PYTHONPATH=$PWD/src uv run uvicorn skillhub.main:app --port 8088`

### 7.2 执行结果

| # | curl 命令 | 实际状态码 | 结果 |
|---|-----------|-----------|------|
| 3.1 | `POST /api/v1/skills` (创建 demo-skill) | 201 | ✅ |
| 3.2 | `GET /api/v1/skills/demo-skill` | 200 | ✅ |
| 3.3 | `PATCH /api/v1/skills/demo-skill` | 200 | ✅ |
| 3.4 | `POST /api/v1/skills/demo-skill/versions` (tar.gz) | 201 | ✅ |
| 3.5 | `GET /api/v1/skills/demo-skill/versions/1.0.0` | 200 | ✅ |
| 3.6a | `POST /api/v1/skills` (重复) | 409 | ✅ |
| 3.6b | `POST /versions` (重复版本) | 409 | ✅ |
| 3.6c | `POST /versions` (非法 tar) | 400 | ✅ |

### 7.3 pytest

```
152 passed, 0 failed, 90% coverage (2.59s)
```
