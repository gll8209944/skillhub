# SH-24 — 联调运行手册：CLI E2E

## 前置

- Docker / Docker Compose v2
- Python 3.11 + `uv`
- 仓库路径下存在 `skillhub/cli` 与 `skillhub/infra/docker-compose.yml`

## 一键（推荐）

```bash
cd skillhub
make e2e
```

## 分步

```bash
cd skillhub
docker compose -f infra/docker-compose.yml up -d
export SKILLHUB_E2E_UP_COMPOSE=0
bash scripts/e2e/run.sh
```

## 仅 pytest（栈与 API 已就绪）

```bash
cd skillhub
export SKILLHUB_CLI_E2E=1
export SKILLHUB_E2E_API_URL=http://127.0.0.1:8899
export SKILLHUB_E2E_KEYCLOAK_URL=http://127.0.0.1:28080
uv run pytest tests/e2e/test_cli_real_stack.py -vv --tb=short --no-cov
```

## 实际执行记录（2026-03-23，开发机）

| 命令 | 结果 |
|------|------|
| `uv run pytest tests/e2e/test_cli_real_stack.py -q --no-cov`（未设 `SKILLHUB_CLI_E2E`） | `3 skipped` |
| `uv run pytest -q`（全量） | `178 passed, 3 skipped` |
| `bash scripts/e2e/run.sh`（Apple Silicon + 默认 `mem_limit` Keycloak） | Keycloak 容器 Java 进程 `Killed`，未进入 pytest |

CI 路径见 `cli-e2e.yml` 首次运行日志。
