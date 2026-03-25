# SH-07 设计文档 — JWT 认证与 RBAC（DS 快照 + 详细设计）

| 文档版本 | 日期 | 状态 |
|---------|------|------|
| v1.0 | 2026-03-22 | 草案 |

**任务包**: SH-07  
**子系统**: SS-AUTH、SS-API  
**DR 覆盖**: US-601（CLI 登录基础）、US-603（RBAC 权限）

---

## 1. DS 快照（Subsystem Requirements）

| DS ID | 标题 | 摘要 | 验收要点 |
|-------|------|------|----------|
| **DS-AUTH-001** | JWT 校验中间件 / 依赖链 | 从 `Authorization: Bearer <jwt>` 提取 token；PyJWT **RS256** 解码；校验 `iss` / `aud` / `exp`；构造请求级 **UserContext** | 合法 JWT 可解析为 Principal；缺 token 时保护路由 401；格式错误 401 |
| **DS-AUTH-002** | JWKS 提供方 + 缓存 | 自 Keycloak OIDC **JWKS** 拉取 JWK Set；**进程内内存缓存**，**TTL 1h**；支持 **自动刷新**（TTL 到期或验签失败触发重拉） | 缓存命中不重复 HTTP；轮换/失效后可恢复验签 |
| **DS-AUTH-003** | RBAC 依赖 | `get_current_user`（可选/必选策略见下）、`require_role(...)`；四角色 **VIEWER / DEVELOPER / TEAM_LEAD / ADMIN** 与能力矩阵一致 | 角色不足 **403**；与 OpenAPI 标注一致 |
| **DS-API-010** | X-Request-ID + structlog | 中间件：无则生成 UUID，回写响应头 **X-Request-ID**；**structlog** 绑定 `request_id`（及可选 `user_sub`） | 日志可检索 request_id；响应头可见 |

**架构原则**：领域层仅依赖 **Principal / UserContext** DTO，不依赖 PyJWT、httpx 或 Keycloak 客户端细节。

---

## 2. 模块与文件布局

```
skillhub/src/skillhub/
├── auth/
│   ├── __init__.py           # 导出公开符号（Principal、deps、异常）
│   ├── models.py             # Principal / UserContext（DS-AUTH-001/003）
│   ├── jwt_validator.py      # RS256 解码 + 声明校验（DS-AUTH-001）
│   ├── jwks_provider.py      # JWKS 拉取 + TTL 缓存 + 刷新（DS-AUTH-002）
│   └── dependencies.py       # get_current_user, require_role（DS-AUTH-003）
├── middleware/
│   └── request_id.py         # X-Request-ID + structlog 绑定（DS-API-010）
└── main.py                   # 注册中间件顺序；为路由挂载认证依赖
```

**依赖关系**：

```
dependencies.py ──→ jwt_validator.py ──→ jwks_provider.py
                         └──→ models.py
request_id.py（独立，最先注册）
```

---

## 3. 配置与外部接口

### 3.1 配置项（`config.Settings`，前缀 `SKILLHUB_`）

| 变量 | 用途 |
|------|------|
| `keycloak_url` | Keycloak 基址（如 `http://localhost:28080`） |
| `keycloak_realm` | Realm 名 |
| `keycloak_client_id` | `aud` / 资源访问角色解析用 client id |
| `jwt_algorithm` | 默认 `RS256` |

**JWKS URL**（推导，不入库硬编码多处）：  
`{keycloak_url}/realms/{keycloak_realm}/protocol/openid-connect/certs`

**Issuer**：`{keycloak_url}/realms/{keycloak_realm}`（与 token `iss` 对齐）

### 3.2 Keycloak 角色映射（约定）

- 优先自 **realm roles** 或 **resource_access[keycloak_client_id].roles** 读取（实现选一种并文档固定，与 Realm 导出一致）。
- 将 Keycloak 角色名 **规范化** 为大写枚举：`VIEWER` | `DEVELOPER` | `TEAM_LEAD` | `ADMIN`（大小写不敏感映射到枚举）。

---

## 4. 数据模型（`auth/models.py`）

```python
from enum import Enum
from pydantic import BaseModel, Field

class Role(str, Enum):
    VIEWER = "VIEWER"
    DEVELOPER = "DEVELOPER"
    TEAM_LEAD = "TEAM_LEAD"
    ADMIN = "ADMIN"

class Principal(BaseModel):
    sub: str
    preferred_username: str | None = None
    email: str | None = None
    roles: frozenset[Role] = Field(default_factory=frozenset)
    # 可选：org_id / tenant_id，自自定义 claim 映射，MVP 可留空
```

- **UserContext**：可与 `Principal` 合并为同一类型，或 `type UserContext = Principal`。
- 禁止在 DTO 中保存原始 JWT 字符串（避免日志泄露）；必要时仅保留 `jti` / `exp` 等审计字段（可选）。

---

## 5. 组件设计

### 5.1 `jwt_validator.py`（DS-AUTH-001）

- **输入**：原始 JWT 字符串、`PyJWKClient` 或抽象「按 kid 取 JWK」回调。
- **步骤**：`jwt.decode(..., algorithms=["RS256"], audience=client_id, issuer=...)`；异常映射为内部 `AuthenticationError`（再被 API 层转为 401）。
- **输出**：`Principal`（`sub`、用户名、角色集合）。

### 5.2 `jwks_provider.py`（DS-AUTH-002）

- **类 `JwksProvider`**：`async` 或同步 `httpx`/`urllib` 拉取 JWKS JSON（与现有栈一致即可）。
- **缓存**：`dict` + `fetched_at`；TTL **3600s**。
- **自动刷新**：  
  - TTL 过期 → 下次验签前重拉；  
  - `InvalidSignatureError` / kid 缺失 → **单次** 失效缓存并重试一次拉取与解码（防抖：同请求内最多一次刷新）。
- **线程/协程安全**：`asyncio.Lock` 或 `threading.Lock` 保护刷新临界区。

### 5.3 `dependencies.py`（DS-AUTH-003）

| 依赖 | 行为 |
|------|------|
| `get_current_user_optional` | 无 Bearer → `None`；有则校验并返回 `Principal` |
| `get_current_user` | 无/非法 → **401** |
| `require_role(*roles: Role)` | 工厂：返回 `Depends` 闭包；**OR 语义**：`principal.roles` 与 `roles` 无交集 → **403**（`ADMIN` 仍 Bypass） |

**与路由结合**：保护写操作使用 `Depends(get_current_user)` + `Depends(require_role(Role.DEVELOPER))`（或按矩阵组合）；公开读路由不注入 `get_current_user`。

### 5.4 RBAC 能力矩阵（MVP）

| 能力 | VIEWER | DEVELOPER | TEAM_LEAD | ADMIN |
|------|:------:|:---------:|:---------:|:-----:|
| 搜索/列表 Skill（GET 集合） | ✓ | ✓ | ✓ | ✓ |
| Skill 详情、版本列表（GET） | ✓ | ✓ | ✓ | ✓ |
| 下载包（GET download） | ✓ | ✓ | ✓ | ✓ |
| 创建 Skill / 发布版本（POST） | ✗ | ✓ | ✓ | ✓ |
| 更新 Skill / 元数据（PATCH） | ✗ | ✓* | ✓ | ✓ |
| 删除 / 下架（DELETE，若有） | ✗ | ✗ | ✓ | ✓ |
| 审核队列（未来接口） | ✗ | ✗ | ✓ | ✓ |

\*「自己的」资源所有权校验属 SH-05/06 业务层；本任务仅在路由层保证 **最低角色**；**ADMIN** Bypass 所有角色检查（`require_role` 内若含 ADMIN 则通过）。

**TEAM_LEAD**：MVP 若无审核 API，在 `require_role` 与 OpenAPI `description` 中注明「预留」。

### 5.5 `middleware/request_id.py`（DS-API-010）

- 读取 `X-Request-ID`；空则 `uuid4().hex`（或 UUID 字符串）。
- `response.headers["X-Request-ID"] = rid`。
- `structlog.contextvars.bind_contextvars(request_id=rid)`；在 `finally` 或中间件出口 `unbind_contextvars("request_id")`（及 `user_sub` 若已绑定）。
- **顺序**：在 `main.py` 中 **先于** CORS 或紧接 Starlette 默认栈，保证全链路有 ID（与团队约定一致即可）。

### 5.6 `main.py` 集成

1. `app.add_middleware(RequestIdMiddleware)`（或 `BaseHTTPMiddleware` 实现）。
2. 注册 `HTTPException` / 自定义 `AuthenticationError`、`AuthorizationError` 处理器，统一 body：  
   `{"error": {"code": "UNAUTHORIZED"|"FORBIDDEN", "message": "...", "detail": null}}`  
   与现有 `_error_response` 风格一致。
3. 为 `skills` / `versions` 路由在 **路由定义处** 为需保护的方法添加 `Depends`（避免全局强制认证导致公开 GET 失效）。

**公开路径（无 token）**（与 SH-07 验收一致，需与 OpenAPI 同步）：

- `GET /api/v1/skills`、`GET /api/v1/skills/{name}`、下载相关 `GET`（以当前 `versions`/`skills` 路由为准）。

**保护路径（需有效 JWT）**：

- `POST /api/v1/skills`、`POST /api/v1/.../versions`、`PATCH`、`DELETE` 等写操作。

---

## 6. 接口规范（对外行为）

### 6.1 HTTP 状态与错误码

| 场景 | HTTP | `error.code` |
|------|------|----------------|
| 无 token 访问保护资源 | 401 | `UNAUTHORIZED` |
| Token 过期、签名错、iss/aud 不匹配 | 401 | `UNAUTHORIZED` |
| 已认证但角色不足 | 403 | `FORBIDDEN` |

### 6.2 日志字段（structlog）

- 必填：`request_id`、`method`、`path`、`status_code`（由访问日志或中间件补充）。
- 认证成功后可选：`user_sub`（不记录完整 JWT）。

---

## 7. 测试设计

### 7.1 单元测试（UT）

| 模块 | 用例 |
|------|------|
| `jwks_provider` | TTL 内二次调用不发起 HTTP（mock client）；过期后重拉；并发刷新只触发一次拉取 |
| `jwt_validator` | mock JWK：合法 payload → Principal；错误 `aud`/`iss`/`exp` → 抛认证异常 |
| `dependencies` | 伪造 `Principal`：`require_role` 缺角色 → 403；ADMIN Bypass |
| `request_id` | 无头 → 响应带头；有头 → 原样透传；contextvar 清理后下一请求不串 |

### 7.2 集成测试（IT）

| 场景 | 期望 |
|------|------|
| 公开 GET | 无 `Authorization` → 200 |
| 保护 POST | 无 token → 401 |
| 保护 POST | 伪造签名或过期 JWT → 401 |
| 保护 POST | 合法 token 角色 DEVELOPER → 201/200（与下游有关） |
| 合法 VIEWER 调 POST | 403 |
| JWKS | 可在测试中用 wiremock/httpx_mock 模拟轮换 jwks |

**夹具**：使用 `pytest` + FastAPI `TestClient` / `AsyncClient`；密钥对与 JWKS JSON 可用静态测试向量。

---

## 8. 开发计划（建议顺序）

| 阶段 | 内容 | 产出 |
|------|------|------|
| P1 | `models.py` + 配置推导 `issuer`/`jwks_uri` | DTO 与常量 |
| P2 | `jwks_provider.py` + UT | 缓存与刷新稳定 |
| P3 | `jwt_validator.py` + UT | 与 PyJWT 打通 |
| P4 | `dependencies.py` + 异常类 + `main.py` 异常处理器 | 401/403 统一体 |
| P5 | `request_id.py` + `main.py` 注册 | DS-API-010 |
| P6 | 路由挂载 Depends + OpenAPI 描述 | 与 SH-05/06 对齐 |
| P7 | IT 覆盖公开/保护/JWKS | CI 绿灯 |

**风险与依赖**：SH-04 Realm 中须存在与矩阵一致的 **Realm/Client 角色**；CLI/Web 后续使用同一 `aud`/`iss`。

---

## 9. 追溯

| DS | DR / 用户故事 | 子系统 |
|----|----------------|--------|
| DS-AUTH-001～003 | US-601、US-603 | SS-AUTH |
| DS-API-010 | US-601（可观测性基线）、横切 API | SS-API |

---

*本文档为 SH-07 实现与评审的单一事实来源（SS-AUTH / SS-API）；代码路径以仓库实际文件为准。*
