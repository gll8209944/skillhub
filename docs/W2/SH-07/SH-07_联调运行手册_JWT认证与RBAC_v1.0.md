# SH-07 联调运行手册 — JWT 认证与 RBAC

## 1. 前置条件

### 1.1 Docker Compose 服务状态检查

JWT 校验依赖 **Keycloak** 可达（JWKS）。建议启动完整栈：

```bash
docker compose -f skillhub/infra/docker-compose.yml ps
docker compose -f skillhub/infra/docker-compose.yml up -d
```

Keycloak 管理控制台：`http://localhost:28080`（默认管理员账号见 compose 中 `KEYCLOAK_ADMIN` / `KEYCLOAK_ADMIN_PASSWORD`）。

健康检查示例（需先起 API）：

```bash
curl -s http://localhost:8000/api/v1/health | jq '.checks.keycloak'
```

### 1.2 后端启动命令

```bash
cd skillhub && uv run uvicorn skillhub.main:app --reload --port 8000
```

### 1.3 环境变量要求

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `SKILLHUB_KEYCLOAK_URL` | `http://localhost:28080` | Keycloak 基址 |
| `SKILLHUB_KEYCLOAK_REALM` | `skillhub` | Realm |
| `SKILLHUB_KEYCLOAK_CLIENT_ID` | `skillhub-api` | JWT `aud` 校验用 |
| `SKILLHUB_JWT_ALGORITHM` | `RS256` | 与 realm 密钥算法一致 |

**说明：** 当前 MVP 下，业务路由（如 `/api/v1/skills`）多数**未**挂载 `Depends(get_current_user)` / `Depends(require_role(...))`；SH-07 主要交付 **可复用的鉴权依赖** 与 **单元测试**。在自建受保护路由时：

- `from skillhub.auth.dependencies import get_current_user, require_role`
- `from skillhub.auth.models import Role`
- 路由参数：`user: Principal = Depends(get_current_user)` 或 `_ = Depends(require_role(Role.ADMIN))`

### 1.4 X-Request-ID 中间件

`RequestIDMiddleware` 已在 `skillhub.main:app` 注册，作用于**全部**请求：

- 请求头可传入 `X-Request-ID`；若省略，服务端生成 UUID。
- 响应头始终带回 `X-Request-ID`。

---

## 2. API 端点清单

| # | 方法 | 路径 | 说明 | 认证 |
|---|------|------|------|------|
| — | — | — | **无新增业务 REST 端点** | — |
| 1 | GET | `/api/v1/health` | 聚合健康（含 Keycloak ready 探测） | 否 |
| 2 | * | `/*` | 任意已有路由 | 按各路由是否注入 `get_current_user` / `require_role` |

---

## 3. 逐步测试命令

### 3.1 验证 X-Request-ID 回显

```bash
curl -sS -D - -o /dev/null http://localhost:8000/api/v1/info | grep -i x-request-id

curl -sS -D - -o /dev/null http://localhost:8000/api/v1/info \
  -H "X-Request-ID: my-trace-001" | grep -i x-request-id
```

**预期：** 响应头中存在 `X-Request-ID`；若客户端传入，则与传入值一致（或以实现为准，当前实现保留客户端值）。

### 3.2 携带 Bearer Token 访问（为后续受保护路由准备）

将 `YOUR_ACCESS_TOKEN` 替换为 Keycloak 颁发的 access token（`aud` 需匹配 `SKILLHUB_KEYCLOAK_CLIENT_ID`）：

```bash
curl -sS http://localhost:8000/api/v1/info \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**预期：** 对当前未鉴权路由仍为 `200`；若你在本地试验路由上添加 `Depends(get_current_user)`，无 token 或非法 token 应返回 **401**，角色不足返回 **403**。

### 3.3 Keycloak 不可达时的行为（可选）

`get_current_user_optional` 在校验失败时会记录警告并返回 `None`；仅当路由使用 `get_current_user` 时才会变为 401。联调时请保证 Keycloak 与 realm 导入配置正确。

---

## 4. 单元测试执行

```bash
cd skillhub && uv run pytest tests/unit/test_auth.py tests/unit/test_request_id.py -v
```

---

## 5. 集成测试执行

仓库中**无**专用 `tests/integration/test_auth*.py`。可用现有集成套件做回归，确认中间件未破坏 HTTP 栈：

```bash
cd skillhub && uv run pytest tests/integration/ -v
```

---

## 6. 已知限制

- MVP 默认不在各 CRUD/解析路由上强制 JWT；生产接入需在路由层显式添加依赖。
- `get_current_user_optional` 在 token 无效时返回 `None`（便于开发容错），与严格 API 网关模式不同，接入时需评审。
- JWKS 拉取与缓存行为见 `skillhub.auth.jwks_provider` / `jwt_validator` 实现。
