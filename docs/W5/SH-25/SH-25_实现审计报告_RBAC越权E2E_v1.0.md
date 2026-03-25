# SH-25 — 实现审计报告（RBAC 越权 E2E）

**版本**: v1.0  
**结论**: Must-fix = 0

## Adoption Status

| 设计项 | 状态 |
|--------|------|
| DS-QA-003 场景矩阵与无副作用 | ✅ `test_rbac_e2e.py` |
| DS-AUTH-005 四角色 + 匿名 | ✅ Principal 夹具 |
| DS-API-011 download-logs + DEVELOPER | ✅ `stats.py` |
| CI Nightly / tag / dispatch | ✅ `skillhub-rbac-e2e.yml` |

## 偏差

| 项 | 说明 |
|----|------|
| DELETE Skill | 产品无此路由；用「禁止发布版本」代替删除类越权 |
| 资源级 ACL | 无「他人 Skill」403；用 TEAM_LEAD 禁止创建代替 |

## Remaining Work（可选）

- PR 必跑 RBAC job（当前按 DEC-4 仅 Nightly/tag/dispatch）
- 独立进程 + Keycloak 的 Level 1 可另开任务
