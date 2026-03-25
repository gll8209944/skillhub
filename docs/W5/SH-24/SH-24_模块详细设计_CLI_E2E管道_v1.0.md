# SH-24 — 模块详细设计：CLI E2E 管道

**版本**: v1.0  

## 组件

| 模块 | 职责 |
|------|------|
| `scripts/e2e/run.sh` | Compose 启停（可关）、端口/Keycloak 健康等待、Alembic、uvicorn 后台、导出 `SKILLHUB_CLI_E2E=1` 跑 pytest |
| `tests/e2e/test_cli_real_stack.py` | 令牌获取、HTTP 造数、`subprocess` 调 `uv run --project cli skillhub …` |
| `.github/workflows/cli-e2e.yml` | `ubuntu-latest` 上执行 `run.sh`；失败上传 `/tmp/skillhub-cli-e2e-api.log` |
| `skillhub/Makefile` | `make e2e` → `run.sh` |

## 认证路径（CI）

- Keycloak realm 预置 `developer` / `dev123`，`skillhub-api` 客户端开启 `directAccessGrants` + secret。
- ROPC 换 `access_token`（aud=`skillhub-api`），写入 `TokenStore` 文件格式 JSON，满足 API JWT 校验。

## 数据流

1. `POST /api/v1/skills` + `POST /api/v1/skills/{name}/versions`（multipart tarball）。
2. CLI `info` → `install` → 断言 `.cursor/skills/{name}` 落盘。

## 非目标

- 不改造 `skillhub login` 交互式 Device Flow（EP 已允许 mock token）。
- 不新增独立 `docker-compose.e2e.yml`（复用 `infra/docker-compose.yml`）。
