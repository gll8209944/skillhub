# SH-18 测试设计 — 端到端验证

**任务包**: SH-18 | **Sprint**: W4 | **版本**: v1.0

---

## 测试策略

| 层级 | 数量 | 范围 |
|------|:----:|------|
| API E2E | ~10 | curl 验证核心端点 |
| Web 页面验证 | ~5 | 5 个页面可访问 |
| 性能采样 | ~3 | 响应时间 |
| DR 追溯 | 25 | 逐条验证 |
| 文档检查 | 3 | README + CHANGELOG + LICENSE |
| **总计** | **~46** | |

---

## API 端到端测试

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-18-01 | `GET /api/v1/skills` | 200 + skills[] |
| TC-18-02 | `GET /api/v1/skills/{name}` | 200 + versions[] |
| TC-18-03 | `GET /api/v1/skills/{name}/versions/{ver}` | 200 + dependencies[] |
| TC-18-04 | `GET /api/v1/skills/{name}/deps?version=X` | 200 + tree |
| TC-18-05 | `GET /api/v1/skills/{name}/rdeps` | 200 + dependents[] |
| TC-18-06 | `GET /api/v1/marketplace.json` | 200 + schema_version |
| TC-18-07 | `GET /api/v1/stats/top` | 200 + items[] |
| TC-18-08 | `GET /api/v1/info` | 200 + name + version |
| TC-18-09 | `POST /api/v1/resolve` (有效) | 200 + install_order[] |
| TC-18-10 | 404 不存在的 Skill | 404 |

## 性能测试

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-18-11 | /api/v1/skills 响应时间 | < 500ms |
| TC-18-12 | /api/v1/skills?q=demo 搜索时间 | < 200ms |
| TC-18-13 | /api/v1/marketplace.json 响应时间 | < 500ms |

## 文档检查

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-18-14 | skillhub/README.md 存在且含必要章节 | ✅ |
| TC-18-15 | skillhub/CHANGELOG.md 含 W1~W4 记录 | ✅ |
| TC-18-16 | skillhub/LICENSE 存在 | ✅ |

---

## DS → TC 追溯

| DS ID | TC IDs |
|-------|--------|
| DS-E2E-001 | TC-18-01~13 |
| DS-E2E-002 | TC-18-14~16 |
| DS-E2E-003 | 25 条 DR 对照表 |
