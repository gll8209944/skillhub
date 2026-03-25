# SH-17 开发计划 — 统计面板 + Claude Code 原生集成

**任务包**: SH-17 | **Sprint**: W4 | **版本**: v1.0

---

## Phase 1: API 层 + 429 处理

| 步骤 | 内容 | 产出 | DS |
|------|------|------|-----|
| 1.1 | `types.ts` 追加 MarketplaceSkill / MarketplaceResponse | 类型定义 | DS-WEB-STATS-003 |
| 1.2 | `client.ts` 追加 fetchMarketplaceJson + RateLimitError + 429 检测 | API 客户端 | DS-WEB-STATS-003, DS-WEB-HTTP-001 |
| 1.3 | `useSkills.ts` 追加 useMarketplaceJson | Hook | DS-WEB-STATS-003 |

## Phase 2: 统计面板页面

| 步骤 | 内容 | 产出 | DS |
|------|------|------|-----|
| 2.1 | `StatsPanel.tsx` — 概览卡片 + 折线图 | 30-day trend | DS-WEB-STATS-001 |
| 2.2 | `StatsPanel.tsx` — 版本分布饼图 + Agent 分布柱状图 | 分布图表 | DS-WEB-STATS-001 |
| 2.3 | `StatsPanel.tsx` — Top 20 排行表 | 排行表 | DS-WEB-STATS-001 |
| 2.4 | `StatsPanel.tsx` — 个人仪表盘区块（认证检测） | MY SKILLS | DS-WEB-STATS-002 |

## Phase 3: Claude Code 集成页面

| 步骤 | 内容 | 产出 | DS |
|------|------|------|-----|
| 3.1 | `MarketplaceJsonPage.tsx` — JSON 预览 + 复制 | 预览页 | DS-WEB-MPJSON-001 |
| 3.2 | `ClaudeCodeGuide.tsx` — 集成说明 + 步骤卡片 | 说明页 | DS-WEB-CLAUDE-001 |

## Phase 4: 路由 + 验证

| 步骤 | 内容 | 产出 |
|------|------|------|
| 4.1 | `App.tsx` 注册 3 个新路由 | 路由 |
| 4.2 | `tsc --noEmit` + `pnpm build` | 构建通过 |
| 4.3 | curl 逐条验证 API | 联调记录 |
