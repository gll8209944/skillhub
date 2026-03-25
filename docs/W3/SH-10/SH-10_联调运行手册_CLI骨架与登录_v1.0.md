# SH-10 联调运行手册 — CLI 骨架与登录

**任务包**: SH-10 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 前置条件

| 项 | 要求 |
|---|------|
| Python | >= 3.11 |
| uv | 已安装 |
| 操作系统 | macOS / Linux |

---

## 2. 环境搭建

```bash
cd skillhub/cli
uv pip install -e ".[dev]"
```

---

## 3. 单元测试运行

```bash
cd skillhub/cli
uv run --python 3.11 pytest tests/ -v --tb=short
```

**预期**: 36 passed, 0 failed

---

## 4. 覆盖率报告

```bash
cd skillhub/cli
uv run --python 3.11 pytest tests/ --cov=skillhub_cli --cov-report=term-missing
```

**预期**: >= 95% 覆盖率

---

## 5. CLI 冒烟测试

```bash
cd skillhub/cli
uv run skillhub --version
# 预期输出: skillhub, version 0.1.0

uv run skillhub --help
# 预期输出: 包含 login, logout, whoami, health 命令

uv run skillhub health
# 预期输出: SkillHub CLI is ready.
```

---

## 6. 集成测试（需要 Keycloak）

> 以下测试需要 Keycloak 实例运行在 `http://localhost:28080`，
> 且已配置 `skillhub` realm 和 `skillhub-cli` public client，
> 启用 Device Authorization Grant。

```bash
# 登录
uv run skillhub login
# → 输出 Device Authorization URL 和 user_code
# → 在浏览器中访问 URL 并输入 code
# → 等待 "Logged in successfully!"

# 查看当前用户
uv run skillhub whoami
# → 输出用户名/邮箱/角色表格

# 登出
uv run skillhub logout
# → "Logged out."

# 验证登出状态
uv run skillhub whoami
# → "Not logged in. Run 'skillhub login' first." + exit 1
```

---

## 7. 配置文件验证

```bash
cat ~/.skillhub/config.toml
# 预期:
# [registry]
# url = "http://localhost:8088"
#
# [defaults]
# agent = "cursor"
#
# [auth]
# keycloak_url = "http://localhost:28080"
```

---

## 8. 问题排查

| 问题 | 排查 |
|------|------|
| `ModuleNotFoundError: tomllib` | 确认 Python >= 3.11 |
| keyring 报错 | 设置 `PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring` 使用文件 fallback |
| Keycloak 连接失败 | 确认 Keycloak 运行在配置的 URL |
