# SH-24 — 开发计划：CLI E2E 管道

| 步骤 | 内容 | 状态 |
|------|------|------|
| 1 | `test_cli_real_stack.py` + pytest marker | 完成 |
| 2 | `scripts/e2e/run.sh`（Compose/迁移/API/ pytest） | 完成 |
| 3 | `Makefile` `e2e` 目标 | 完成 |
| 4 | `.github/workflows/cli-e2e.yml` | 完成 |
| 5 | P3–P8 文档 + CHANGELOG + ICR + pipeline-state | 完成 |

## 验收（EP AC）

- [x] `.github/workflows/cli-e2e.yml`
- [x] CI 自动 Compose + API
- [x] 健康检查轮询
- [x] ≥3 主链路：whoami（登录替代）、search、info+install
- [x] 日志可判定成败 + artifact
- [x] 本地 `make e2e`
- [ ] 主干 CI 成功率 ≥95%（待合并后观察）
- [x] 单次目标 ≤15 min（workflow `timeout-minutes: 20` 上限内）
