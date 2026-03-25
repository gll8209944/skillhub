# SH-25 — 开发计划：RBAC 越权 E2E

| 步骤 | 内容 | 状态 |
|------|------|------|
| 1 | `RecordDownloadRequest` + `POST /api/v1/download-logs` | 完成 |
| 2 | `test_rbac_e2e.py` 夹具与 11 条用例 | 完成 |
| 3 | `skillhub-rbac-e2e.yml` | 完成 |
| 4 | 文档 P3–P7 与 CHANGELOG | 完成 |

## 验收

- [x] ≥8 越权/鉴权场景
- [x] 四类角色 + 匿名覆盖
- [x] 401/403 可区分
- [x] 拒绝写路径无副作用（DB 计数/字段）
- [x] Nightly / tag / 手动 workflow
- [x] CI 日志 `-vv` + `--log-cli-level=INFO`
