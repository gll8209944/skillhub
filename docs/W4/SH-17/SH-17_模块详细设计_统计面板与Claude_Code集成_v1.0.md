# SH-17 模块详细设计 — 统计面板 + Claude Code 原生集成

**任务包**: SH-17 | **Sprint**: W4 | **版本**: v1.0

---

## 1. API 类型定义 (DS-WEB-STATS-003)

**文件**: `src/api/types.ts`（追加）

```typescript
export interface MarketplaceSkill {
  name: string;
  namespace: string;
  display_name: string;
  description: string;
  category: string;
  latest_version: string | null;
  download_count: number;
  tags: string[];
}

export interface MarketplaceResponse {
  schema_version: string;
  skills: MarketplaceSkill[];
  generated_at: string;
}
```

## 2. API 客户端扩展 (DS-WEB-STATS-003)

**文件**: `src/api/client.ts`（追加）

```typescript
export function fetchMarketplaceJson(): Promise<MarketplaceResponse> {
  return request<MarketplaceResponse>("/marketplace.json");
}
```

## 3. 429 限流处理 (DS-WEB-HTTP-001)

**文件**: `src/api/client.ts`（修改 request 函数）

```typescript
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { ... });
  if (res.status === 429) {
    const retryAfter = res.headers.get("Retry-After");
    throw new RateLimitError(retryAfter ? parseInt(retryAfter, 10) : 30);
  }
  if (!res.ok) { ... }
  return res.json() as Promise<T>;
}

export class RateLimitError extends Error {
  retryAfterSeconds: number;
  constructor(seconds: number) {
    super(`Rate limited. Retry after ${seconds}s`);
    this.retryAfterSeconds = seconds;
  }
}
```

**TanStack Query 全局配置**: `src/main.tsx`

```typescript
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failureCount, error) => {
        if (error instanceof RateLimitError) return failureCount < 3;
        return failureCount < 1;
      },
      retryDelay: (attemptIndex, error) => {
        if (error instanceof RateLimitError) return error.retryAfterSeconds * 1000;
        return Math.min(1000 * 2 ** attemptIndex, 30000);
      },
    },
  },
});
```

## 4. TanStack Query Hook (DS-WEB-STATS-003)

**文件**: `src/hooks/useSkills.ts`（追加）

```typescript
export function useMarketplaceJson() {
  return useQuery({
    queryKey: ["marketplace-json"],
    queryFn: () => fetchMarketplaceJson(),
    staleTime: 120_000,
  });
}
```

## 5. StatsPanel 页面 (DS-WEB-STATS-001 + 002)

**文件**: `src/pages/StatsPanel.tsx`（新建）

### 数据流
```
useStatsTop(20) → Top 20 排行数据
useSkillList({sort:"downloads",size:100}) → 全量下载数据（派生图表）
useMarketplaceJson() → marketplace 元信息
OIDC context → isAuthenticated → 个人仪表盘
```

### 页面结构
```
┌─ DOWNLOAD STATISTICS ─────────────────────────────────────────┐
│ ┌─ 30-DAY TREND ──────────┐ ┌─ OVERVIEW CARDS ─────────────┐ │
│ │ AreaChart (Recharts)     │ │ Total Skills | Total DL     │ │
│ │                          │ │ Published Today | Avg DL     │ │
│ └──────────────────────────┘ └──────────────────────────────┘ │
│ ┌─ VERSION DIST ──┐ ┌─ AGENT DIST ──┐ ┌─ TOP 20 ─────────┐ │
│ │ PieChart         │ │ BarChart       │ │ Table/List       │ │
│ └──────────────────┘ └────────────────┘ └──────────────────┘ │
│ ┌─ MY SKILLS (login required) ──────────────────────────────┐ │
│ │ Grid cards: skill name + version + download_count         │ │
│ └───────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────┘
```

## 6. MarketplaceJsonPage (DS-WEB-MPJSON-001)

**文件**: `src/pages/MarketplaceJsonPage.tsx`（新建）

```
┌─ MARKETPLACE.JSON ────────────────────────────────────────────┐
│ URL: /api/v1/marketplace.json [COPY URL]                      │
│ ┌─ JSON Preview ────────────────────────────────────────────┐ │
│ │ { "schema_version": "1.0", "skills": [...], ... }         │ │
│ │ (格式化 + 语法高亮)                                         │ │
│ └───────────────────────────────────────────────────────────┘ │
│ Stats: {N} skills, generated at {datetime}  [COPY JSON]       │
└───────────────────────────────────────────────────────────────┘
```

## 7. ClaudeCodeGuide (DS-WEB-CLAUDE-001)

**文件**: `src/pages/ClaudeCodeGuide.tsx`（新建）

纯展示页，无 API 调用。内容：
1. "CLAUDE CODE INTEGRATION" 标题
2. 步骤指引卡片：Step 1~3
3. marketplace.json URL + 复制按钮
4. Cursor vs Claude Code 安装对比表

## 8. 路由注册 (DS-WEB-STATS-003)

**文件**: `src/App.tsx`（修改）

```typescript
<Route path="stats" element={<StatsPanel />} />
<Route path="marketplace-json" element={<MarketplaceJsonPage />} />
<Route path="claude-code" element={<ClaudeCodeGuide />} />
```
