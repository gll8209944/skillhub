# SH-21 — 实现审计报告（download_logs HTTP）

**版本**: v1.0  

## Adoption Status

| 设计项 | 状态 | 说明 |
|--------|------|------|
| POST 路径 `/api/v1/download-logs` | ✅ | `main.py` prefix + `stats` router |
| Body `{ skill_name, version }` | ✅ | `RecordDownloadRequest` |
| 201 + 响应体 | ✅ | `RecordDownloadResponse` |
| 401/403 | ✅ | JWT + `require_role(DEVELOPER)` |
| 422 缺字段 | ✅ | Pydantic |
| 404 未知技能 | ✅ | service `False` → `HTTPException` |
| 非幂等 | ✅ | 每次成功插入一行 |
| 与 `download_logs` 模型一致 | ✅ | 复用 `StatsService` 原逻辑 |

## Implementation Checklist

- [x] DOC-IS 与 OpenAPI/代码一致
- [x] DOC-DD 与分层一致
- [x] DOC-TD 用例已落地（RBAC 文件内）

## 问题清单

| 级别 | 项 | 状态 |
|------|-----|------|
| Must-fix | 无 | — |
| Should-fix | 全量 L1 需 Compose + 真实 JWT curl（与 SH-25 同债） | 已记入 TVS Level 2 |

## Remaining Work

- **可选**：独立 `test_sh21_*.py` 拆分（当前与 RBAC 同 DB 夹具，减少重复引擎）。

**Must-fix**: 0 — **Gate 5b PASS**
