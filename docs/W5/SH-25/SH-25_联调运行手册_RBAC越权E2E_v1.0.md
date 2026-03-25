# SH-25 — 联调运行手册：RBAC 越权 E2E

## 前置

- Python 3.11+
- 仓库根目录下 `skillhub/`

## 命令

```bash
cd skillhub
uv sync --all-extras
uv run pytest tests/integration/test_rbac_e2e.py -vv --tb=short --log-cli-level=INFO
uv run pytest -q
```

## 实际执行记录（2026-03-23，SH-21 对齐后刷新）

- **RBAC 专集**（含同文件 SH-21 场景）：`14 passed`（约 2.4s）
- **全量**：`181 passed`, 3 skipped（约 4.6s）
- **联调级别**：Level 2 — ASGITransport + SQLite，Principal 依赖覆盖（与现有 integration 一致）；未启动独立 uvicorn/Keycloak。

### 代表性 HTTP 语义（由 pytest 断言）

| 用例 | 方法 | 路径 | 状态码 |
|------|------|------|--------|
| TC-25-01 | POST | /api/v1/skills | 401 |
| TC-25-02 | POST | /api/v1/skills | 403 |
| TC-25-05 | POST | /api/v1/download-logs | 401 |
| TC-25-06 | POST | /api/v1/download-logs | 403 |
| TC-25-09 | POST | /api/v1/skills | 201 |
| TC-25-10 | POST | /api/v1/download-logs | 201 |
| TC-25-11 | GET | /api/v1/stats/trends?days=7 | 200 |
| TC-21-03 | POST | /api/v1/download-logs（缺 `skill_name`） | 422 |
| TC-21-04 | POST | /api/v1/download-logs（未知技能） | 404 |
| TC-21-05 | POST/GET | download-logs + trends | 201 / 200（合计 +1） |
