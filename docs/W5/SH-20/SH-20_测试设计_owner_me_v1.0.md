# SH-20 — 测试设计

## 集成（`tests/integration/test_skill_api.py`）

| ID | 场景 | 期望 |
|----|------|------|
| TC-20-01 | 切换 JWT sub，创建两用户 Skill，`owner=me` | 仅本人 name |
| TC-20-02 | `client_anon` + `owner=me` | 401 |
| TC-20-03 | `owner=me&page=2&size=1&sort=name` | 分页形态正确 |
| TC-20-04 | `owner=me&sort=downloads` | 200，`total`≥2 |
| TC-20-05 | 新 sub 无用户行 + `owner=me` | 200，`items=[]` |
| TC-20-06 | `owner=alice` | 400 |

## 单元

- `test_skill_service`：`create_skill` 传入 `Principal` + mock `ensure_from_principal`。

## 前端

- 构建 `pnpm run build`；手动/E2E 后续补强。
