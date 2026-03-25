# SH-21 — 测试设计（download_logs HTTP）

**版本**: v1.0  

## 用例矩阵

| ID | 场景 | 预期 |
|----|------|------|
| TC-21-01 | DEVELOPER + 有效 body + 已存在技能 | **201**，body 含 skill_name/version，日志 +1 |
| TC-21-02 | 匿名 POST | **401**，无写入 |
| TC-21-03 | 缺 `skill_name` | **422** |
| TC-21-04 | 不存在 `skill_name` | **404**，无写入 |
| TC-21-05 | 写入后 `GET /api/v1/stats/trends` | 近 7 日 `downloads` 合计 +1 |
| TC-21-06 | （回归）CLI/其他路径未改 | 由全量 pytest 与既有 E2E 覆盖 |

## 实现位置

- `skillhub/tests/integration/test_rbac_e2e.py`：TC-25-05/06/10（401/403/201）+ TC-21-03/04/05
- `skillhub/tests/unit/test_stats_service.py`：`record_download` 返回 True/False

## 追溯

- EP `execution-plans/skillhub-mvp/phase-5-v1.1-remediation/SH-21.md` Test Cases
