# SH-24 — 接口规范：CI 与本地入口

**版本**: v1.0  

## GitHub Actions

| 项 | 约定 |
|----|------|
| workflow 文件 | `.github/workflows/cli-e2e.yml` |
| job 名 | `cli-e2e` |
| `timeout-minutes` | `20` |
| 触发 | `workflow_dispatch`、对 `skillhub/**` 的 `push`/`pull_request`、`cron: 30 3 * * *` |

## 环境变量（run.sh / pytest）

| 变量 | 默认 | 说明 |
|------|------|------|
| `SKILLHUB_E2E_UP_COMPOSE` | `1` | `0` 时跳过 `docker compose up`（栈已起） |
| `SKILLHUB_E2E_API_URL` | `http://127.0.0.1:8899` | API 基址 |
| `SKILLHUB_E2E_KEYCLOAK_URL` | `http://127.0.0.1:28080` | 令牌端点 |
| `SKILLHUB_CLI_E2E` | （pytest 内置） | 必须为 `1` 才执行 e2e 用例 |
| `SKILLHUB_DATABASE_URL` 等 | 见 `run.sh` | 与 `Settings` 前缀 `SKILLHUB_` 对齐 |

## 本地

```bash
cd skillhub
make e2e
```

等价于 `bash scripts/e2e/run.sh`。

## Keycloak 令牌（测试专用）

- `POST {KEYCLOAK}/realms/skillhub/protocol/openid-connect/token`
- `grant_type=password`，`client_id=skillhub-api`，`client_secret=skillhub-api-secret`，`username=developer`，`password=dev123`
