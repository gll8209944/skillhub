# SH-10 接口规范 — CLI 骨架与登录

**任务包**: SH-10 | **Sprint**: W3 | **版本**: v1.0

---

## 1. CLI 命令接口

### 1.1 全局选项

```bash
skillhub --version    # 输出: skillhub, version 0.1.0
skillhub --help       # 输出: 所有可用命令列表
```

### 1.2 login

```bash
skillhub login
```

| 项 | 说明 |
|---|------|
| 功能 | Device Authorization Grant 登录 |
| 参数 | 无 |
| 输出 | Rich panel: 验证 URL + user_code → spinner 等待 → 成功提示 |
| 退出码 | 0 成功, 1 认证失败/超时 |
| 副作用 | token 写入 keyring 或 `~/.skillhub/credentials.json` |

### 1.3 logout

```bash
skillhub logout
```

| 项 | 说明 |
|---|------|
| 功能 | 清除本地 token |
| 参数 | 无 |
| 输出 | "Logged out." |
| 退出码 | 0 |
| 副作用 | keyring 删除 + credentials.json 删除 |

### 1.4 whoami

```bash
skillhub whoami
```

| 项 | 说明 |
|---|------|
| 功能 | 显示当前登录用户信息 |
| 参数 | 无 |
| 输出 | Rich table: Username / Email / Roles |
| 退出码 | 0 已登录, 1 未登录 |

---

## 2. Python 内部接口

### 2.1 AuthPort 协议

```python
class AuthPort(Protocol):
    def initiate_device_auth(self) -> DeviceAuthResponse:
        """发起设备授权请求。返回 device_code + user_code + verification_uri。"""

    def poll_token(self, device_code: str, interval: int) -> TokenPair:
        """轮询 token 端点直到用户完成授权。阻塞调用。
        Raises: AuthenticationError, DeviceAuthTimeoutError"""

    def refresh_token(self, refresh_token: str) -> TokenPair:
        """使用 refresh_token 获取新的 token 对。
        Raises: AuthenticationError"""
```

### 2.2 TokenStorePort 协议

```python
class TokenStorePort(Protocol):
    def save(self, token: TokenPair) -> None:
        """持久化 token。keyring 优先，fallback 文件。"""

    def load(self) -> TokenPair | None:
        """读取 token。无 token 返回 None。"""

    def clear(self) -> None:
        """清除所有存储的 token。"""
```

### 2.3 httpx 客户端工厂

```python
def create_api_client(
    config: CliConfig,
    ensure_auth: EnsureAuthUseCase | None = None
) -> httpx.Client:
    """创建带认证的 httpx 客户端。
    - base_url: 来自 config.registry_url
    - timeout: 30s 总计, 5s 连接
    - retry: 3 次（仅 5xx + 连接错误）
    - headers: X-Request-ID (UUID), Authorization (Bearer, 可选)
    """
```

---

## 3. Keycloak 外部接口

### 3.1 Device Authorization 端点

```
POST /realms/skillhub/protocol/openid-connect/auth/device
Content-Type: application/x-www-form-urlencoded

client_id=skillhub-cli&scope=openid+profile+email
```

**200 响应**:
```json
{
  "device_code": "GmRh...",
  "user_code": "ABCD-EFGH",
  "verification_uri": "http://localhost:28080/realms/skillhub/device",
  "verification_uri_complete": "http://localhost:28080/realms/skillhub/device?user_code=ABCD-EFGH",
  "expires_in": 600,
  "interval": 5
}
```

### 3.2 Token 轮询端点

```
POST /realms/skillhub/protocol/openid-connect/token
Content-Type: application/x-www-form-urlencoded

grant_type=urn:ietf:params:oauth:grant-type:device_code
&client_id=skillhub-cli
&device_code=GmRh...
```

**200 响应** (授权成功):
```json
{
  "access_token": "eyJhb...",
  "refresh_token": "eyJhb...",
  "token_type": "Bearer",
  "expires_in": 300,
  "refresh_expires_in": 1800,
  "scope": "openid profile email"
}
```

**400 响应** (等待中):
```json
{ "error": "authorization_pending" }
```

### 3.3 Token 刷新端点

```
POST /realms/skillhub/protocol/openid-connect/token
Content-Type: application/x-www-form-urlencoded

grant_type=refresh_token&client_id=skillhub-cli&refresh_token=eyJhb...
```

---

## 4. 配置文件格式

### 4.1 `~/.skillhub/config.toml`

```toml
[registry]
url = "http://localhost:8088"

[defaults]
agent = "cursor"    # "cursor" | "claude-code"
```

### 4.2 `~/.skillhub/credentials.json`（fallback）

```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "expires_at": 1711123456.0,
  "refresh_expires_at": 1711125000.0,
  "token_type": "Bearer"
}
```

文件权限: `0600`（仅所有者可读写）
