# SH-17 测试设计 — 统计面板 + Claude Code 原生集成

**任务包**: SH-17 | **Sprint**: W4 | **版本**: v1.0

---

## 测试策略

| 层级 | 数量 | 范围 |
|------|:----:|------|
| 构建验证 | 2 | `tsc --noEmit` + `pnpm build` |
| API 联调 | 4 | curl 验证后端端点 |
| 功能验证 | 8 | 浏览器中验证各页面交互 |
| **总计** | **14** | |

---

## 构建测试

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-17-01 | `tsc --noEmit` | 零错误 |
| TC-17-02 | `pnpm build` | 构建成功 |

## API 联调测试

| TC ID | 端点 | 方法 | 预期 |
|-------|------|------|------|
| TC-17-03 | `/api/v1/stats/top?limit=20` | GET | 200 + items[] |
| TC-17-04 | `/api/v1/marketplace.json` | GET | 200 + schema_version + skills[] |
| TC-17-05 | `/api/v1/skills?sort=downloads&size=100` | GET | 200 + items[] |
| TC-17-06 | `/api/v1/stats/top?limit=0` | GET | 422 (参数校验) |

## 功能验证测试

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-17-07 | `/stats` 页面加载 | 显示 4 个图表区域 + Top 20 表 |
| TC-17-08 | `/stats` 折线图渲染 | AreaChart 渲染无控制台错误 |
| TC-17-09 | `/stats` 饼图+柱状图渲染 | PieChart + BarChart 渲染正确 |
| TC-17-10 | `/stats` Top 20 排行表 | 数据按下载量降序 |
| TC-17-11 | `/marketplace-json` 页面加载 | JSON 格式化显示 + skills 数量 |
| TC-17-12 | `/marketplace-json` 复制功能 | 复制 URL/JSON 到剪贴板 |
| TC-17-13 | `/claude-code` 页面加载 | 步骤卡片 + 命令显示 |
| TC-17-14 | 429 错误处理 | RateLimitError 抛出 + 友好提示 |

---

## DS → TC 追溯

| DS ID | TC IDs |
|-------|--------|
| DS-WEB-STATS-001 | TC-17-01~02, TC-17-07~10 |
| DS-WEB-STATS-002 | TC-17-07 |
| DS-WEB-MPJSON-001 | TC-17-04, TC-17-11~12 |
| DS-WEB-CLAUDE-001 | TC-17-13 |
| DS-WEB-HTTP-001 | TC-17-14 |
| DS-WEB-STATS-003 | TC-17-03~06 |
