# SH-24 — DS 快照（NFR-TEST-001）

**版本**: v1.0  
**DR**: NFR-TEST-001 — CLI 真实链路 E2E 自动化  

## DS-QA-002（SS-QA）

- **陈述**: 提供可复现的 CLI E2E 管道：CI 与本地共用 Compose + 迁移 + API 启动 + pytest 子进程 CLI。
- **验收**: `cli-e2e.yml` 存在；失败时保留 API 日志 artifact；单次流水线目标 ≤15 min。

## DS-CLI-013（SS-CLI，复用）

- **陈述**: 在真实 `registry_url` 下执行 `whoami` / `search` / `info` / `install`；认证采用 EP 允许的 **mock token**（Keycloak ROPC + `skillhub-api` 客户端写入 `credentials.json`）。
- **验收**: 三条用例 green（见 DOC-TD）。

## DS-INFRA-009（SS-INFRA）

- **陈述**: `docker-compose.yml` 启动 PG/Redis/MinIO/Keycloak；脚本等待 TCP 与 Keycloak 容器 `healthy`。
- **验收**: `scripts/e2e/run.sh` 可独立执行。

## DS-API-012（SS-API）

- **陈述**: E2E 通过 HTTP 发布 Skill + 版本，供 CLI `info`/`install` 断言；`/api/v1/health` 全绿后进入 CLI 步骤。
- **验收**: 健康检查 `status=healthy` 作为门禁。
