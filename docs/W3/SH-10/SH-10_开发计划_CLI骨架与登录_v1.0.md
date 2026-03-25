# SH-10 开发计划 — CLI 骨架与登录

**任务包**: SH-10 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 开发阶段

### Phase 1: 域层 + 配置管理（DS-CLI-003, DS-CLI-004）

| 步骤 | 内容 | 产出 |
|------|------|------|
| 1.1 | 创建 `domain/token.py` — TokenPair + UserInfo dataclass | 域模型 |
| 1.2 | 创建 `domain/config.py` — CliConfig dataclass | 域模型 |
| 1.3 | 创建 `infrastructure/config_manager.py` — TOML 读写 | 配置管理 |
| 1.4 | 编写 TC-10-01~08 单元测试 | 8 UT |

### Phase 2: 认证基础设施（DS-AUTH-004, DS-CLI-005）

| 步骤 | 内容 | 产出 |
|------|------|------|
| 2.1 | 创建 `application/ports.py` — AuthPort + TokenStorePort 协议 | 端口定义 |
| 2.2 | 创建 `infrastructure/keycloak_auth.py` — Device Auth Grant 实现 | Keycloak 适配器 |
| 2.3 | 创建 `infrastructure/token_store.py` — keyring + file 双策略 | Token 存储 |
| 2.4 | 编写 TC-10-09~17 单元测试 | 9 UT |

### Phase 3: 应用层用例（DS-CLI-006）

| 步骤 | 内容 | 产出 |
|------|------|------|
| 3.1 | 创建 `application/auth_usecases.py` — 4 个用例 | 用例层 |
| 3.2 | 编写 TC-10-18~24 单元测试 | 7 UT |

### Phase 4: CLI 命令 + httpx 工厂（DS-CLI-002, DS-CLI-007）

| 步骤 | 内容 | 产出 |
|------|------|------|
| 4.1 | 创建 `rich_utils.py` — Rich 输出封装 | UI 工具 |
| 4.2 | 创建 `infrastructure/http_client.py` — httpx 工厂 | HTTP 客户端 |
| 4.3 | 创建 `commands/auth.py` — login/logout/whoami 命令 | Click 命令 |
| 4.4 | 更新 `main.py` — 注册命令 + 依赖注入 | 入口扩展 |
| 4.5 | 编写 TC-10-25~26 + TC-10-IT-01~08 | 2 UT + 8 IT |
| 4.6 | 更新 `pyproject.toml` — 添加 click/rich/httpx/keyring 依赖 | 依赖管理 |

---

## 2. 依赖清单

```toml
[project]
dependencies = [
    "click>=8.1",
    "rich>=13.0",
    "httpx>=0.27",
    "keyring>=25.0",
    "pyjwt[crypto]>=2.8",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-mock>=3.12",
]

[project.scripts]
skillhub = "skillhub_cli.main:cli"
```

---

## 3. AC → Phase 映射

| AC | Phase |
|----|:-----:|
| `skillhub --version` 显示版本号 | 4 |
| `skillhub --help` 显示所有可用命令 | 4 |
| `skillhub login` Device Auth Grant | 2 + 3 + 4 |
| Token 存储：keyring → fallback file | 2 |
| `skillhub logout` 清除 token | 3 + 4 |
| `skillhub whoami` 显示用户信息 | 3 + 4 |
| Token 自动刷新 | 3 |
| httpx client 配置 | 4 |
| 全局配置 `~/.skillhub/config.toml` | 1 |
| Rich 美化输出 | 4 |

---

## 4. 风险与应对

| 风险 | 概率 | 影响 | 应对 |
|------|:----:|:----:|------|
| Keycloak Device Auth Grant 未启用 | 中 | 阻塞 login | 检查 Realm 客户端配置，确认 `oauth2-device-authorization-grant` 已启用 |
| keyring 在 CI 环境不可用 | 高 | 测试失败 | CI 中设置 `PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring`，测试 fallback 路径 |
| 路径含空格（macOS iCloud） | 中 | 配置文件读写异常 | `~/.skillhub/` 使用 `Path.home()` 始终指向无空格的 home 目录 |
