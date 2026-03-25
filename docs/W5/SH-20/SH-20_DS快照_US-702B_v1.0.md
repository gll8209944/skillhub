# SH-20 — DS 快照（US-702B）

## 追溯

| 项 | 内容 |
|----|------|
| OR / US | US-702B 查看我的已发布 Skill |
| DR | PRD-1.1-002 |
| 子系统 | SS-API、SS-WEB、SS-AUTH |

## 子系统需求（DS）

| DS ID | 说明 |
|-------|------|
| DS-API-009 | `GET /api/v1/skills` 支持 `owner=me`，按当前用户 `users.keycloak_sub` → `skills.author_id` 过滤 |
| DS-AUTH-006 | `owner=me` 仅允许已认证；`sub` 来自 JWT，禁止任意用户 ID |
| DS-WEB-003 | 路由 `/my-skills`：列表 + 空态 + 跳转统计页 |

## 数据与约束

- `skills.author_id` → `users.id`；创建 Skill 时 `ensure_from_principal` 写入发布者。
- `owner` 查询参数仅允许字面量 `me`，否则 400。

## 影响

- 依赖 SH-07（JWT）、SH-15（Web 登录壳）；与 SH-19 统计入口衔接。
