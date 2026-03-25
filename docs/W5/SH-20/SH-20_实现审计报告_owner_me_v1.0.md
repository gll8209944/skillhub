# SH-20 — 实现审计报告

**Must-fix**: 0  

## Adoption Status

| 项 | 状态 |
|----|------|
| `owner=me` + 401/400 | ✅ |
| JWT `sub` → `users.keycloak_sub` → `author_id` | ✅ |
| 创建 Skill 写 `author_id` | ✅ |
| 分页/排序组合 | ✅ IT 覆盖 |
| Web `/my-skills` + 统计入口 | ✅ |
| 仅允许 `me` | ✅ |

## 问题

- **Should-fix**：历史 Skill（`author_id` 为空）不会出现在任何人的 `owner=me` 结果中 — 符合新数据模型，可接受。
- **Nice**：Playwright E2E 登录态列表。

## Remaining Work

无阻塞项。
