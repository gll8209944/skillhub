# SH-10 模块详细设计 — CLI 骨架与登录

**任务包**: SH-10 | **Sprint**: W3 | **版本**: v1.0
**DS 覆盖**: DS-CLI-002 ~ DS-CLI-007, DS-AUTH-004

---

## 1. 模块总览

SH-10 为 SkillHub CLI 建立完整的命令行框架和认证体系，采用 DDD 分层架构。

```
skillhub/cli/src/skillhub_cli/
├── main.py                      # Click 入口（DS-CLI-002）
├── rich_utils.py                # Rich 输出封装（DS-CLI-002）
├── domain/
│   ├── __init__.py
│   ├── token.py                 # TokenPair + UserInfo（DS-CLI-004）
│   └── config.py                # CliConfig 域模型（DS-CLI-003）
├── application/
│   ├── __init__.py
│   ├── ports.py                 # AuthPort + TokenStorePort 协议（DS-CLI-006）
│   └── auth_usecases.py         # 4 用例（DS-CLI-006）
├── infrastructure/
│   ├── __init__.py
│   ├── keycloak_auth.py         # Device Auth Grant（DS-AUTH-004）
│   ├── token_store.py           # keyring + file（DS-CLI-005）
│   ├── config_manager.py        # TOML 读写（DS-CLI-003）
│   └── http_client.py           # httpx 工厂（DS-CLI-007）
└── commands/
    ├── __init__.py
    └── auth.py                  # login/logout/whoami Click 命令
```

---

## 2. 域层（Domain）

### 2.1 DS-CLI-004: TokenPair + UserInfo

```python
@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_at: float        # Unix timestamp
    refresh_expires_at: float
    token_type: str = "Bearer"

    def is_access_expired(self, buffer_seconds: int = 30) -> bool:
        return time.time() >= (self.expires_at - buffer_seconds)

    def is_refresh_expired(self) -> bool:
        return time.time() >= self.refresh_expires_at

@dataclass(frozen=True)
class UserInfo:
    sub: str
    preferred_username: str
    email: str | None
    realm_roles: list[str]
    name: str | None
```

### 2.2 DS-CLI-003: CliConfig

```python
@dataclass
class CliConfig:
    registry_url: str = "http://localhost:8088"
    default_agent: str = "cursor"  # "cursor" | "claude-code"
```

---

## 3. 应用层（Application）

### 3.1 DS-CLI-006: 端口定义

```python
class AuthPort(Protocol):
    def initiate_device_auth(self) -> DeviceAuthResponse: ...
    def poll_token(self, device_code: str, interval: int) -> TokenPair: ...
    def refresh_token(self, refresh_token: str) -> TokenPair: ...

class TokenStorePort(Protocol):
    def save(self, token: TokenPair) -> None: ...
    def load(self) -> TokenPair | None: ...
    def clear(self) -> None: ...

@dataclass(frozen=True)
class DeviceAuthResponse:
    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str | None
    expires_in: int
    interval: int
```

### 3.2 DS-CLI-006: 用例

| 用例 | 输入 | 输出 | 端口调用 |
|------|------|------|---------|
| LoginUseCase | — | TokenPair | AuthPort.initiate → AuthPort.poll → TokenStorePort.save |
| LogoutUseCase | — | None | TokenStorePort.clear |
| WhoAmIUseCase | — | UserInfo | TokenStorePort.load → JWT decode |
| EnsureAuthUseCase | — | str (access_token) | TokenStorePort.load → 过期检测 → AuthPort.refresh → TokenStorePort.save |

**EnsureAuthUseCase 流程**:
1. `token = store.load()` → None 则 raise `NotLoggedInError`
2. `token.is_refresh_expired()` → True 则 raise `SessionExpiredError`
3. `token.is_access_expired()` → True 则 `new_token = auth.refresh_token(token.refresh_token)` → `store.save(new_token)` → 返回 `new_token.access_token`
4. 否则返回 `token.access_token`

---

## 4. 基础设施层（Infrastructure）

### 4.1 DS-AUTH-004: Keycloak Device Auth Grant

```python
class KeycloakDeviceAuth:
    REALM = "skillhub"
    CLIENT_ID = "skillhub-cli"

    def __init__(self, keycloak_url: str, http_client: httpx.Client):
        self.base_url = f"{keycloak_url}/realms/{self.REALM}/protocol/openid-connect"

    def initiate_device_auth(self) -> DeviceAuthResponse:
        resp = self.http_client.post(
            f"{self.base_url}/auth/device",
            data={"client_id": self.CLIENT_ID, "scope": "openid profile email"}
        )
        resp.raise_for_status()
        # 解析 device_code, user_code, verification_uri, interval

    def poll_token(self, device_code: str, interval: int) -> TokenPair:
        while True:
            resp = self.http_client.post(f"{self.base_url}/token", data={
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "client_id": self.CLIENT_ID,
                "device_code": device_code,
            })
            if resp.status_code == 200:
                return self._parse_token_response(resp.json())
            elif resp.json().get("error") == "authorization_pending":
                time.sleep(interval)
            elif resp.json().get("error") == "slow_down":
                interval += 1
                time.sleep(interval)
            else:
                raise AuthenticationError(resp.json().get("error_description", "Unknown error"))

    def refresh_token(self, refresh_token: str) -> TokenPair:
        resp = self.http_client.post(f"{self.base_url}/token", data={
            "grant_type": "refresh_token",
            "client_id": self.CLIENT_ID,
            "refresh_token": refresh_token,
        })
        resp.raise_for_status()
        return self._parse_token_response(resp.json())
```

### 4.2 DS-CLI-005: TokenStore 双策略

```python
class TokenStore:
    SERVICE_NAME = "skillhub"
    ACCOUNT = "token"
    FALLBACK_PATH = Path.home() / ".skillhub" / "credentials.json"

    def save(self, token: TokenPair) -> None:
        data = json.dumps(asdict(token))
        try:
            keyring.set_password(self.SERVICE_NAME, self.ACCOUNT, data)
        except (NoKeyringError, KeyringError):
            self._save_file(data)

    def load(self) -> TokenPair | None:
        try:
            data = keyring.get_password(self.SERVICE_NAME, self.ACCOUNT)
        except (NoKeyringError, KeyringError):
            data = self._load_file()
        if data is None:
            return None
        return TokenPair(**json.loads(data))

    def clear(self) -> None:
        try:
            keyring.delete_password(self.SERVICE_NAME, self.ACCOUNT)
        except (NoKeyringError, KeyringError, PasswordDeleteError):
            pass
        if self.FALLBACK_PATH.exists():
            self.FALLBACK_PATH.unlink()

    def _save_file(self, data: str) -> None:
        self.FALLBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.FALLBACK_PATH.write_text(data)
        self.FALLBACK_PATH.chmod(0o600)
```

### 4.3 DS-CLI-003: ConfigManager

```python
class ConfigManager:
    CONFIG_PATH = Path.home() / ".skillhub" / "config.toml"

    def load(self) -> CliConfig:
        if not self.CONFIG_PATH.exists():
            config = CliConfig()
            self.save(config)
            return config
        data = tomllib.loads(self.CONFIG_PATH.read_text())
        return CliConfig(
            registry_url=data.get("registry", {}).get("url", "http://localhost:8088"),
            default_agent=data.get("defaults", {}).get("agent", "cursor"),
        )

    def save(self, config: CliConfig) -> None:
        self.CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        content = f'[registry]\nurl = "{config.registry_url}"\n\n[defaults]\nagent = "{config.default_agent}"\n'
        self.CONFIG_PATH.write_text(content)
```

### 4.4 DS-CLI-007: httpx 客户端工厂

```python
def create_api_client(config: CliConfig, ensure_auth: EnsureAuthUseCase) -> httpx.Client:
    transport = httpx.HTTPTransport(retries=3)
    client = httpx.Client(
        base_url=config.registry_url,
        timeout=httpx.Timeout(30.0, connect=5.0),
        transport=transport,
    )
    client.headers["X-Request-ID"] = str(uuid4())
    try:
        access_token = ensure_auth.execute()
        client.headers["Authorization"] = f"Bearer {access_token}"
    except NotLoggedInError:
        pass  # 匿名访问（部分 API 允许）
    return client
```

---

## 5. 适配器层（Commands）

### 5.1 DS-CLI-002: Click 命令

```python
@cli.command()
@click.pass_context
def login(ctx):
    """Login to SkillHub registry via Device Authorization Grant."""
    auth_port = ctx.obj["auth_port"]
    store = ctx.obj["token_store"]
    use_case = LoginUseCase(auth_port, store)

    with create_spinner("Initiating login..."):
        device_resp = use_case.initiate()

    print_panel(
        f"Visit: [link]{device_resp.verification_uri}[/link]\n"
        f"Code:  [bold]{device_resp.user_code}[/bold]",
        title="Device Authorization"
    )

    with create_spinner("Waiting for authorization..."):
        token = use_case.complete(device_resp.device_code, device_resp.interval)

    print_success(f"Logged in successfully!")

@cli.command()
@click.pass_context
def logout(ctx):
    """Logout and clear stored credentials."""
    LogoutUseCase(ctx.obj["token_store"]).execute()
    print_success("Logged out.")

@cli.command()
@click.pass_context
def whoami(ctx):
    """Display current user information."""
    info = WhoAmIUseCase(ctx.obj["token_store"]).execute()
    if info is None:
        print_error("Not logged in. Run 'skillhub login' first.")
        raise SystemExit(1)
    table = Table(title="Current User")
    table.add_column("Field"); table.add_column("Value")
    table.add_row("Username", info.preferred_username)
    table.add_row("Email", info.email or "N/A")
    table.add_row("Roles", ", ".join(info.realm_roles))
    console.print(table)
```

---

## 6. 错误处理

| 异常 | 触发场景 | 用户提示 |
|------|---------|---------|
| `NotLoggedInError` | whoami/ensure_auth 时无 token | "Not logged in. Run `skillhub login` first." |
| `SessionExpiredError` | refresh_token 已过期 | "Session expired. Please `skillhub login` again." |
| `AuthenticationError` | Keycloak 返回非预期错误 | "Authentication failed: {detail}" |
| `ConfigError` | config.toml 格式无效 | "Invalid config at ~/.skillhub/config.toml: {detail}" |
| `httpx.ConnectError` | 注册中心不可达 | "Cannot connect to {url}. Check registry_url in config." |

---

## 7. 依赖注入组装

在 `main.py` 的 Click group callback 中组装依赖：

```python
@click.group()
@click.version_option(version="0.1.0", prog_name="skillhub")
@click.pass_context
def cli(ctx):
    """SkillHub CLI - Skill package manager for Cursor & Claude Code."""
    ctx.ensure_object(dict)
    config_mgr = ConfigManager()
    config = config_mgr.load()
    keycloak_url = config.registry_url.replace("/api", "").rstrip("/")
    # 组装端口实现
    ctx.obj["config"] = config
    ctx.obj["token_store"] = TokenStore()
    ctx.obj["auth_port"] = KeycloakDeviceAuth(
        keycloak_url=f"http://localhost:28080",  # Keycloak 独立端口
        http_client=httpx.Client(timeout=30.0)
    )
```
