# SH-17 接口规范 — 统计面板 + Claude Code 原生集成

**任务包**: SH-17 | **Sprint**: W4 | **版本**: v1.0

---

## 后端 API（已有，前端调用）

| 端点 | 方法 | 参数 | 响应 | 来源 |
|------|------|------|------|------|
| `/api/v1/stats/top` | GET | `?limit=N` (1~100) | `{items: [{name,display_name,download_count,latest_version}], limit}` | SH-09 |
| `/api/v1/marketplace.json` | GET | — | `MarketplaceResponse` | SH-09 |
| `/api/v1/skills` | GET | `?sort=downloads&size=100` | `PaginatedSkills` | SH-05 |
| `/api/v1/skills/{name}` | GET | — | `SkillDetail` | SH-05 |

## 前端路由

| 路由 | 组件 | 说明 |
|------|------|------|
| `/stats` | `StatsPanel` | 统计面板 |
| `/marketplace-json` | `MarketplaceJsonPage` | marketplace.json 预览 |
| `/claude-code` | `ClaudeCodeGuide` | Claude Code 集成指引 |

## 前端 Hooks 接口

| Hook | 输入 | 输出 | queryKey |
|------|------|------|----------|
| `useStatsTop(limit)` | limit 数字 | `StatsTopResponse` | `["stats-top", limit]` |
| `useSkillList(params)` | SearchParams | `PaginatedSkills` | `["skills", params]` |
| `useMarketplaceJson()` | — | `MarketplaceResponse` | `["marketplace-json"]` |

## 错误处理

| HTTP 状态码 | 处理方式 |
|------------|---------|
| 429 | 抛出 `RateLimitError`，TanStack Query 自动重试（最多 3 次，间隔 Retry-After 秒） |
| 4xx/5xx | 抛出通用 Error，UI 显示错误提示 |
