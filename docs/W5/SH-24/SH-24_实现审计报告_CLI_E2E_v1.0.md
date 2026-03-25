# SH-24 — 实现审计报告：CLI E2E 管道

**版本**: v1.0  
**Must-fix**: 0  

## Adoption（设计 vs 实现）

| 设计项 | 状态 |
|--------|------|
| workflow `cli-e2e.yml` | ✅ |
| Compose + Alembic + uvicorn + pytest | ✅ `run.sh` |
| 本地 `make e2e` | ✅ |
| mock token（ROPC）+ whoami/search/info/install | ✅ |
| 失败 API 日志 artifact | ✅ |

## Must-fix

- 无。

## Should-fix

- 合并后观察 `cli-e2e` 实际耗时，必要时对镜像拉取加缓存或拆 job。

## Nice-to-have

- Apple Silicon 上 Keycloak `mem_limit` 调大或提供 `compose.override` 示例。
