# SH-20 — 模块详细设计：owner=me 与个人仪表盘

## 后端

- **UserRepository**（`repositories/user_repo.py`）：`get_by_keycloak_sub`、`ensure_from_principal`（创建时 upsert 用户行）。
- **SkillService.create_skill**：接收 `Principal`，`ensure_from_principal` 后设置 `Skill.author_id`。
- **SkillService.search_skills**：`owner_principal` 非空时解析 `author_id`，无用户行则空分页；否则传入 `SkillRepository.search_skills(..., author_id=)`。
- **SkillRepository.search_skills**：`author_id` 时 `WHERE skills.author_id = :id`。
- **API** `list_skills`：`owner` Query；`get_current_user_optional`；`owner=me` 且无用户 → 401；`owner` 非 `me` 且非空 → 400。

## 前端

- **SearchParams.owner**：`'me'`；`fetchSkills` 追加 query。
- **useSkillList**：可选 `enabled`（未登录不请求 `owner=me`）。
- **MySkills**：OIDC 未登录空态 + 登录按钮；已登录列表/空态文案；链接 `/stats`。

## 错误语义

| 场景 | HTTP |
|------|------|
| `owner=me` 未带有效 JWT | 401 |
| `owner=alice` | 400 |
| 已登录、`sub` 无 DB 行 | 200 空列表 |
