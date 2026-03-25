# SH-20 — 接口规范：`owner=me`

## `GET /api/v1/skills`

新增 Query：

| 参数 | 类型 | 说明 |
|------|------|------|
| `owner` | string 可选 | 仅允许 `me`；与 `page`/`size`/`sort`/`order`/`q`/`category`/`tags` 组合 |

### 行为

- **无 `owner`**：与 SH-05 一致，匿名可访问。
- **`owner=me`**：必须 `Authorization: Bearer` 有效 JWT；按当前 `sub` 对应 `users.keycloak_sub` 解析 `author_id`，过滤 `skills.author_id`。
- **`owner` 存在且 ≠ `me`**：`400`，`detail` 说明仅支持 `me`。

### 响应

沿用 `PaginatedSkillsResponse`（`items` / `total` / `page` / `size` / `pages`）。
