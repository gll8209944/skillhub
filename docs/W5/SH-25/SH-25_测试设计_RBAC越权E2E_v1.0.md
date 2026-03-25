# SH-25 — 测试设计：RBAC 越权 E2E

## 用例映射

| ID | 场景 | 预期 |
|----|------|------|
| TC-25-01 | 匿名 `POST /skills` | 401；skills 行数不变 |
| TC-25-02 | VIEWER `POST /skills` | 403；skills 行数不变 |
| TC-25-03 | VIEWER `PATCH /skills/{seed}` | 403；display_name 不变 |
| TC-25-04 | VIEWER `POST /skills/{seed}/versions` | 403 |
| TC-25-05 | 匿名 `POST /download-logs` | 401；download_logs 行数不变 |
| TC-25-06 | VIEWER `POST /download-logs` | 403；download_logs 行数不变 |
| TC-25-07 | VIEWER 任意 403 响应体 | 含 `Role` 或 `DEVELOPER` 提示 |
| TC-25-08 | TEAM_LEAD `POST /skills` | 403 |
| TC-25-09 | ADMIN `POST /skills` | 201 |
| TC-25-10 | DEVELOPER 发布版本 + `POST /download-logs` | 发布 **201**；`download-logs` **201** + body；logs +1 |
| TC-25-11 | VIEWER `GET /stats/trends` | 200；含 `trends` |
| TC-21-03 | DEVELOPER `POST /download-logs` 缺 `skill_name` | 422 |
| TC-21-04 | DEVELOPER `POST /download-logs` 未知技能 | 404；logs 不变 |
| TC-21-05 | DEVELOPER 写入后 `GET /stats/trends` | trends 窗口内 downloads 合计 +1 |

> TC-21-* 与 SH-21 AC 对齐，与 SH-25 共用 `test_rbac_e2e.py` 夹具。

## 自动化

- 文件：`skillhub/tests/integration/test_rbac_e2e.py`
- 标记：`pytest.mark.anyio`

## CI

- `.github/workflows/skillhub-rbac-e2e.yml`：先 RBAC 文件 `-vv` 日志，再全量回归。
