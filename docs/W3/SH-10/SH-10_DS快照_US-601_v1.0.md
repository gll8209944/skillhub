# SH-10 DS 快照 — CLI 骨架 + login 命令

**任务包**: SH-10 | **Sprint**: W3 | **日期**: 2026-03-22
**覆盖 DR**: US-601（CLI 登录）
**涉及子系统**: SS-CLI, SS-AUTH
**接口关系**: IR-CLI-AUTH（SS-CLI → SS-AUTH, HTTPS OAuth2 Device Auth Grant）

---

## 1. 变更影响分析

### 1.1 正向追溯（US-601 → 现有 DS/MOD）
- **DS-AUTH-001** (Keycloak skillhub Realm 配置) — W1 已建立 Realm + 客户端，SH-10 消费其 Device Auth 客户端
- **DS-AUTH-002** (OIDC 客户端配置) — SH-10 使用 `skillhub-cli` 客户端的 Device Auth Grant 端点
- **DS-CLI-001** (CLI 应用骨架) — W1/P0 已建立 Click 入口，SH-10 扩展命令组

### 1.2 反向追溯（受影响的 DR/DS）
- SH-11~14 的所有 CLI 命令将依赖 SH-10 输出的 **httpx 客户端工厂** 和 **认证上下文**
- 不影响 W1/W2 已完成的后端 DS

### 1.3 影响范围摘要
- **新增**: 7 条 DS（下述）
- **修改**: DS-CLI-001（扩展命令注册）
- **复用**: DS-AUTH-001/002/003（Keycloak 配置层，不修改）

---

## 2. DS 拆解

### DS-CLI-002: Click 命令组入口 + Rich 输出工具

| 属性 | 值 |
|------|-----|
| **ID** | DS-CLI-002 |
| **子系统** | SS-CLI |
| **DR** | US-601 |
| **批次** | W3 |
| **验证** | UT |

**描述**: 扩展现有 `cli()` Click 入口，注册 `login`/`logout`/`whoami` 命令组。`--version` 显示语义版本号，`--help` 列出所有可用命令。封装 Rich Console 工具函数：`print_success()`、`print_error()`、`print_panel()`、`create_spinner()`，供所有 SH-10~14 命令复用。

**接口**:
- `@cli.command() def login()`
- `@cli.command() def logout()`
- `@cli.command() def whoami()`
- `rich_utils.py`: `print_success()`, `print_error()`, `print_panel()`, `create_spinner()`

---

### DS-CLI-003: TOML 全局配置管理

| 属性 | 值 |
|------|-----|
| **ID** | DS-CLI-003 |
| **子系统** | SS-CLI |
| **DR** | US-601 |
| **批次** | W3 |
| **验证** | UT |

**描述**: 读写 `~/.skillhub/config.toml`，首次运行自动创建默认配置。配置项：`registry_url`（默认 `http://localhost:8088`）、`default_agent`（默认 `cursor`，可选 `claude-code`）。提供 `get_config()` 和 `save_config()` 接口。目录不存在时自动创建 `~/.skillhub/`。

**数据结构**:
```toml
[registry]
url = "http://localhost:8088"

[defaults]
agent = "cursor"
```

---

### DS-CLI-004: TokenPair 域模型 + 过期策略

| 属性 | 值 |
|------|-----|
| **ID** | DS-CLI-004 |
| **子系统** | SS-CLI |
| **DR** | US-601 |
| **批次** | W3 |
| **验证** | UT |

**描述**: 纯域逻辑，不依赖 IO。`TokenPair` 数据类持有 `access_token`、`refresh_token`、`expires_at`、`refresh_expires_at`、`token_type`。提供 `is_access_expired(buffer_seconds=30)` 和 `is_refresh_expired()` 纯函数。`UserInfo` 数据类持有从 JWT claims 中提取的 `sub`、`preferred_username`、`email`、`realm_roles`。

---

### DS-AUTH-004: Keycloak Device Authorization Grant 适配器

| 属性 | 值 |
|------|-----|
| **ID** | DS-AUTH-004 |
| **子系统** | SS-AUTH |
| **DR** | US-601 |
| **批次** | W3 |
| **验证** | UT + IT |

**描述**: 实现 `AuthPort` 接口。通过 httpx 调用 Keycloak 的两个端点：
1. `POST /realms/skillhub/protocol/openid-connect/auth/device` → 获取 `device_code` + `user_code` + `verification_uri`
2. 轮询 `POST /realms/skillhub/protocol/openid-connect/token`（grant_type=`urn:ietf:params:oauth:grant-type:device_code`）→ 获取 access/refresh token

处理轮询中的 `authorization_pending` / `slow_down` 状态码。`refresh_token()` 方法使用 `grant_type=refresh_token` 刷新。

**依赖**: DS-AUTH-001 (Keycloak Realm)、DS-AUTH-002 (OIDC 客户端)

---

### DS-CLI-005: TokenStore 双策略持久化

| 属性 | 值 |
|------|-----|
| **ID** | DS-CLI-005 |
| **子系统** | SS-CLI |
| **DR** | US-601 |
| **批次** | W3 |
| **验证** | UT |

**描述**: 实现 `TokenStorePort` 接口。优先尝试 `keyring.set_password("skillhub", "token", json_data)`，若 `keyring` 后端不可用（`NoKeyringError`）则回退到 `~/.skillhub/credentials.json`（`chmod 600`）。提供 `save(token_pair)`、`load() -> Optional[TokenPair]`、`clear()` 三个方法。`load()` 时自动校验 JSON 结构完整性。

**安全约束**: refresh_token 不得出现在日志输出中。

---

### DS-CLI-006: 认证用例编排

| 属性 | 值 |
|------|-----|
| **ID** | DS-CLI-006 |
| **子系统** | SS-CLI |
| **DR** | US-601 |
| **批次** | W3 |
| **验证** | UT |

**描述**: 应用层用例，编排端口调用：
- **LoginUseCase**: 调用 `AuthPort.initiate_device_auth()` → 展示 URL/code → `AuthPort.poll_token()` → `TokenStorePort.save()`
- **LogoutUseCase**: `TokenStorePort.clear()`
- **WhoAmIUseCase**: `TokenStorePort.load()` → 解码 JWT claims → 返回 `UserInfo`
- **EnsureAuthUseCase**: `TokenStorePort.load()` → `is_access_expired()` → 是则 `AuthPort.refresh_token()` → `TokenStorePort.save()` → 返回有效 access_token

禁止在用例中包含 HTTP 细节或 UI 逻辑。

---

### DS-CLI-007: 带认证的 httpx 客户端工厂

| 属性 | 值 |
|------|-----|
| **ID** | DS-CLI-007 |
| **子系统** | SS-CLI |
| **DR** | US-601 |
| **批次** | W3 |
| **验证** | UT |

**描述**: 工厂函数 `create_api_client() -> httpx.Client`，配置：
- `base_url` 来自 `DS-CLI-003` 全局配置
- `timeout = httpx.Timeout(30.0, connect=5.0)`
- 自动重试：`httpx` + `tenacity`（3 次，指数退避，仅对 5xx 和连接错误）
- `X-Request-ID` header：每次请求生成 UUID
- `Authorization: Bearer {access_token}` header：通过 `EnsureAuthUseCase` 自动获取/刷新

为 SH-11~14 的所有 API 调用提供统一客户端。

---

## 3. DS → DR 追溯矩阵

| DS ID | DS 标题 | SS | DR | 验证 |
|-------|---------|:--:|:--:|:----:|
| DS-CLI-002 | Click 命令组 + Rich 工具 | SS-CLI | US-601 | UT |
| DS-CLI-003 | TOML 全局配置管理 | SS-CLI | US-601 | UT |
| DS-CLI-004 | TokenPair 域模型 + 过期策略 | SS-CLI | US-601 | UT |
| DS-AUTH-004 | Keycloak Device Auth Grant 适配器 | SS-AUTH | US-601 | UT+IT |
| DS-CLI-005 | TokenStore 双策略持久化 | SS-CLI | US-601 | UT |
| DS-CLI-006 | 认证用例编排 | SS-CLI | US-601 | UT |
| DS-CLI-007 | httpx 客户端工厂 | SS-CLI | US-601 | UT |

---

## 4. DDD 分层视图

```
skillhub-cli/src/skillhub_cli/
├── main.py                    # Click 入口 + 命令注册 (DS-CLI-002)
├── rich_utils.py              # Rich 输出工具 (DS-CLI-002)
├── domain/
│   ├── __init__.py
│   ├── token.py               # TokenPair + UserInfo (DS-CLI-004)
│   └── config.py              # GlobalConfig (DS-CLI-003)
├── application/
│   ├── __init__.py
│   ├── auth_usecases.py       # Login/Logout/WhoAmI/EnsureAuth (DS-CLI-006)
│   └── ports.py               # AuthPort + TokenStorePort 协议 (DS-CLI-006)
├── infrastructure/
│   ├── __init__.py
│   ├── keycloak_auth.py       # Device Auth Grant (DS-AUTH-004)
│   ├── token_store.py         # keyring + file fallback (DS-CLI-005)
│   ├── config_manager.py      # TOML 读写 (DS-CLI-003)
│   └── http_client.py         # httpx 工厂 (DS-CLI-007)
└── commands/
    ├── __init__.py
    └── auth.py                # login/logout/whoami Click 命令 (DS-CLI-002)
```

---

## 5. 与现有 DS 的关系

| 现有 DS | 关系 | 说明 |
|---------|:----:|------|
| DS-AUTH-001 | 消费 | Keycloak `skillhub` Realm 已配置，SH-10 使用其 Device Auth 端点 |
| DS-AUTH-002 | 消费 | `skillhub-cli` 客户端已创建，SH-10 使用其 client_id |
| DS-AUTH-003 | 消费 | RBAC 角色映射，`whoami` 命令展示用户角色 |
| DS-CLI-001 | 扩展 | 现有 Click 骨架，SH-10 扩展命令注册 |
