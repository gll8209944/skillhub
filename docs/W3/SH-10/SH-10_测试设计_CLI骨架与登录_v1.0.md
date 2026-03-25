# SH-10 测试设计 — CLI 骨架与登录

**任务包**: SH-10 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 测试策略

| 层级 | 数量 | 范围 |
|------|:----:|------|
| UT（域 + 应用 + 基础设施 mock） | ~20 | TokenPair / Config / 用例 / Store / Auth |
| IT（CLI 端到端 + Keycloak mock） | ~8 | Click invoke + 完整流程 |
| **总计** | **~28** | |

---

## 2. 单元测试用例

### 2.1 DS-CLI-004: TokenPair 域模型

| TC ID | 用例 | 输入 | 预期 |
|-------|------|------|------|
| TC-10-01 | access token 未过期 | expires_at = now + 60s | `is_access_expired()` → False |
| TC-10-02 | access token 已过期 | expires_at = now - 1s | `is_access_expired()` → True |
| TC-10-03 | access token 即将过期（buffer 内） | expires_at = now + 20s, buffer=30 | `is_access_expired(30)` → True |
| TC-10-04 | refresh token 未过期 | refresh_expires_at = now + 1800 | `is_refresh_expired()` → False |
| TC-10-05 | refresh token 已过期 | refresh_expires_at = now - 1s | `is_refresh_expired()` → True |

### 2.2 DS-CLI-003: ConfigManager

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-10-06 | 首次加载（无文件） | 创建默认 config.toml + 返回默认值 |
| TC-10-07 | 正常加载 | 正确解析 registry_url 和 default_agent |
| TC-10-08 | 保存配置 | 写入合法 TOML 文件 |

### 2.3 DS-CLI-005: TokenStore

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-10-09 | keyring 可用时 save/load | keyring.set_password 被调用，load 返回正确 TokenPair |
| TC-10-10 | keyring 不可用 fallback 文件 | credentials.json 被写入，权限 0o600 |
| TC-10-11 | clear 清除 keyring + 文件 | 两处均被清理 |
| TC-10-12 | load 无数据 | 返回 None |

### 2.4 DS-AUTH-004: KeycloakDeviceAuth

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-10-13 | initiate 成功 | 返回 DeviceAuthResponse（mock httpx） |
| TC-10-14 | poll 等待后成功 | 第一次 authorization_pending → 第二次 200 → 返回 TokenPair |
| TC-10-15 | poll slow_down | interval 递增 |
| TC-10-16 | poll 错误 | raise AuthenticationError |
| TC-10-17 | refresh 成功 | 返回新 TokenPair |

### 2.5 DS-CLI-006: 用例

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-10-18 | LoginUseCase 完整流程 | initiate → poll → save 被依次调用 |
| TC-10-19 | LogoutUseCase | clear 被调用 |
| TC-10-20 | WhoAmIUseCase 已登录 | 返回 UserInfo（解码 JWT mock） |
| TC-10-21 | WhoAmIUseCase 未登录 | 返回 None |
| TC-10-22 | EnsureAuth — token 有效 | 直接返回 access_token |
| TC-10-23 | EnsureAuth — access 过期需刷新 | 调用 refresh + save → 返回新 token |
| TC-10-24 | EnsureAuth — refresh 过期 | raise SessionExpiredError |

### 2.6 DS-CLI-007: httpx 客户端

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-10-25 | 创建已认证客户端 | headers 含 Authorization + X-Request-ID |
| TC-10-26 | 创建匿名客户端 | headers 含 X-Request-ID，无 Authorization |

---

## 3. 集成测试用例

| TC ID | 用例 | 方式 | 预期 |
|-------|------|------|------|
| TC-10-IT-01 | `skillhub --version` | Click CliRunner | 输出含 "0.1.0" |
| TC-10-IT-02 | `skillhub --help` | Click CliRunner | 输出含 "login", "logout", "whoami" |
| TC-10-IT-03 | `skillhub login` mock 流程 | CliRunner + mock AuthPort | exit 0 + "Logged in" |
| TC-10-IT-04 | `skillhub logout` | CliRunner + 预存 token | exit 0 + "Logged out" |
| TC-10-IT-05 | `skillhub whoami` 已登录 | CliRunner + 预存 token | exit 0 + 用户名表格 |
| TC-10-IT-06 | `skillhub whoami` 未登录 | CliRunner + 空 store | exit 1 + "Not logged in" |
| TC-10-IT-07 | login mock — 设备授权超时 | CliRunner + mock timeout | exit 1 + 错误提示 |
| TC-10-IT-08 | token 自动刷新 | mock access 过期 + refresh 有效 | refresh 被调用 + 新 token 存储 |

---

## 4. DS → TC 追溯

| DS ID | TC IDs |
|-------|--------|
| DS-CLI-002 | TC-10-IT-01, IT-02, IT-03, IT-04, IT-05, IT-06 |
| DS-CLI-003 | TC-10-06, 07, 08 |
| DS-CLI-004 | TC-10-01, 02, 03, 04, 05 |
| DS-AUTH-004 | TC-10-13, 14, 15, 16, 17 |
| DS-CLI-005 | TC-10-09, 10, 11, 12 |
| DS-CLI-006 | TC-10-18, 19, 20, 21, 22, 23, 24 |
| DS-CLI-007 | TC-10-25, 26 |
