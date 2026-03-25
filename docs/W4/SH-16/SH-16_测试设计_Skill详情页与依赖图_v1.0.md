# SH-16 测试设计 — Skill 详情页 + 依赖关系图

**任务包**: SH-16 | **Sprint**: W4 | **版本**: v1.0

---

## 测试策略

| 层级 | 数量 | 范围 |
|------|:----:|------|
| 后端 UT/IT（回归） | 已有 | 确保 /skills/{name}, /deps, /versions 端点无回归 |
| 前端构建验证 | 1 | `tsc --noEmit` + `pnpm build` 零错误 |
| API 联调 | ~7 | curl 逐条验证后端端点 |
| 手动功能验证 | ~5 | 浏览器中验证各交互 |
| **总计** | **~13** | |

---

## 单元/构建测试

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-16-01 | TypeScript 编译检查 (`tsc --noEmit`) | 零错误 |
| TC-16-02 | Vite 生产构建 (`pnpm build`) | 构建成功，产出 dist/ |
| TC-16-03 | 后端测试回归 (`pytest`) | 全部通过，无新增失败 |

## API 联调测试

| TC ID | 端点 | 方法 | 参数 | 预期 |
|-------|------|------|------|------|
| TC-16-04 | `/api/v1/skills` | GET | — | 200 + skills 列表 |
| TC-16-05 | `/api/v1/skills/{name}` | GET | 已有 skill name | 200 + 详情含 versions[] |
| TC-16-06 | `/api/v1/skills/{name}` | GET | 不存在的 name | 404 |
| TC-16-07 | `/api/v1/skills/{name}/versions/{ver}` | GET | 已有版本 | 200 + dependencies[] |
| TC-16-08 | `/api/v1/skills/{name}/deps?version=X` | GET | 已有版本 | 200 + tree 结构 |
| TC-16-09 | `/api/v1/skills/{name}/rdeps` | GET | 已有 name | 200 + dependents[] |
| TC-16-10 | `/api/v1/stats/top` | GET | — | 200 + items[] |

## 功能验证测试

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-16-11 | 详情页加载中状态 | 显示 Spin 组件 |
| TC-16-12 | 详情页 404 状态 | 显示 "SKILL NOT FOUND" + 返回按钮 |
| TC-16-13 | 版本切换 → 依赖图更新 | 切换版本后依赖列表和树刷新 |
| TC-16-14 | 依赖节点点击跳转 | 跳转到对应 Skill 详情页 |
| TC-16-15 | 安装命令复制 | 复制 `skillhub install name@version` 到剪贴板 |

---

## DS → TC 追溯

| DS ID | TC IDs |
|-------|--------|
| DS-WEB-DETAIL-001 | TC-16-01~03, TC-16-11, TC-16-12 |
| DS-WEB-DETAIL-002 | TC-16-07, TC-16-13, TC-16-15 |
| DS-WEB-DETAIL-003 | TC-16-01, TC-16-02 |
| DS-WEB-DETAIL-004 | TC-16-08, TC-16-09, TC-16-13, TC-16-14 |
| DS-WEB-DETAIL-005 | TC-16-04~10 |
