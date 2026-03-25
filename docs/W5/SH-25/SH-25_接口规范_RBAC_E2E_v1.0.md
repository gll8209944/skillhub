# SH-25 — 接口规范（RBAC E2E 相关）

## 新增：记录下载事件

| 项 | 说明 |
|----|------|
| Method / Path | `POST /api/v1/download-logs` |
| Auth | Bearer JWT；须具备 `DEVELOPER` 角色（`ADMIN` 等同） |
| Request JSON | `{ "skill_name": string, "version": string }` |
| 成功 | `201 Created`，JSON `{ "skill_name", "version" }`（与 SH-21 一致） |
| 未认证 | `401` `{"detail":"Authentication required"}`（FastAPI 默认） |
| 权限不足 | `403` `{"detail":"Role 'DEVELOPER' required"}` |
| 校验失败（缺字段等） | `422`（Pydantic） |
| 未知 `skill_name` | `404` `{"detail":"Skill not found"}` |

## 既有端点（RBAC 断言引用）

| Path | 角色要求 |
|------|----------|
| `POST /api/v1/skills` | DEVELOPER+ |
| `PATCH /api/v1/skills/{name}` | DEVELOPER+ |
| `POST /api/v1/skills/{name}/versions` | DEVELOPER+ |
| `GET /api/v1/stats/trends` | 任意已认证用户（`get_current_user`） |
