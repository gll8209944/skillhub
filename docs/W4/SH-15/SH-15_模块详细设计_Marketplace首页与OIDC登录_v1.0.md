# SH-15 模块详细设计 — Marketplace 首页与 OIDC 登录 v1.0

| 项目 | 内容 |
|------|------|
| 任务包 | SH-15 — Marketplace 首页 + OIDC 登录 |
| 涉及子系统 | SS-WEB, SS-AUTH |
| 覆盖 DS | DS-WEB-015-01 ~ DS-WEB-015-06, DS-AUTH-015-01 ~ DS-AUTH-015-03 |

---

## 1. 模块总览

SH-15 属于纯前端集成任务，将已有的 Mock UI 替换为真实后端 API 数据源，并集成 Keycloak OIDC 认证。模块拆分如下：

```
skillhub/web/src/
├── api/                      # M1: API 客户端层
│   ├── types.ts              # TypeScript 类型定义（对齐后端 Schema）
│   └── client.ts             # HTTP 请求封装（fetch + 错误处理）
├── auth/                     # M2: 认证模块
│   └── oidc-config.ts        # OIDC 客户端配置
├── hooks/                    # M3: 数据层 Hooks
│   ├── useSkills.ts          # TanStack Query hooks（列表/详情/统计/版本/依赖）
│   └── useSearch.ts          # debounce hook
├── components/               # M4: 布局组件
│   └── Layout.tsx            # 顶部导航栏（搜索 + 登录/登出）
├── pages/                    # M5: 页面组件
│   └── Marketplace.tsx       # Marketplace 首页（分类 + 排序 + 卡片网格 + 分页）
├── main.tsx                  # M6: 应用入口（Provider 嵌套）
└── App.tsx                   # M7: 路由配置
```

---

## 2. M1: API 客户端层

### 2.1 types.ts — 类型定义

| 类型名 | 用途 | 对齐后端 Schema |
|--------|------|----------------|
| `SkillSummary` | 列表卡片数据 | `SkillSummaryResponse` |
| `SkillDetail` | 详情页数据 (含 versions) | `SkillDetailResponse` |
| `PaginatedSkills` | 分页列表响应 | `PaginatedSkillsResponse` |
| `SearchParams` | 查询参数 | `list_skills()` Query 参数 |
| `VersionSummary` | 版本摘要 | `VersionSummaryResponse` |
| `VersionDetailResponse` | 版本详情 (含 dependencies) | `VersionDetailResponse` |
| `DependencyInfo` | 依赖信息 | `DependencyInfo` |
| `DependencyTreeNode` / `DependencyTreeResponse` | 依赖树 | `DependencyTreeResponse` |
| `ReverseDepsResponse` | 反向依赖 | `ReverseDepsResponse` |
| `StatsTopResponse` | 下载量 TOP N | `StatsTopResponse` |

**SearchParams 字段**：

| 字段 | 类型 | 对齐后端参数 | 说明 |
|------|------|-------------|------|
| `q` | `string?` | `q: str?` | 全文搜索关键词 |
| `tags` | `string?` | `tags: str?` | 逗号分隔的标签 |
| `sort` | `"downloads" \| "updated" \| "name" \| "relevance"` | `sort: str = "downloads"` | 排序字段 |
| `order` | `"asc" \| "desc"` | `order: str = "desc"` | 排序方向 |
| `page` | `number?` | `page: int = 1` | 页码 |
| `size` | `number?` | `size: int = 20` | 每页数量 |

### 2.2 client.ts — HTTP 客户端

```
request<T>(path, init?) → fetch(BASE + path) → 统一错误处理
  ├── fetchSkills(params) → GET /skills?{URLSearchParams}
  ├── fetchSkillDetail(name) → GET /skills/{name}
  ├── fetchStatsTop(limit) → GET /stats/top?limit={N}
  ├── fetchVersionDetail(name, version) → GET /skills/{name}/versions/{version}
  └── fetchDependencyTree(name, version) → GET /skills/{name}/deps?version={version}
```

**设计决策**：
- BASE 路径 `/api/v1` 为相对路径，依赖 Vite proxy 转发到后端 `:8100`
- 错误处理：尝试解析 JSON error.message，fallback 到 HTTP 状态码
- 未携带 Authorization header（公开 API 不需要；受保护 API 待后续任务包）

---

## 3. M2: 认证模块

### 3.1 oidc-config.ts — OIDC 配置

| 配置项 | 值 | 说明 |
|--------|-----|------|
| authority | `http://localhost:28080/realms/skillhub` | Keycloak OIDC Discovery URL |
| client_id | `skillhub-web` | 公共客户端 (PKCE) |
| redirect_uri | `${window.location.origin}/` | 登录回调地址 |
| post_logout_redirect_uri | `${window.location.origin}/` | 登出后跳转地址 |
| response_type | `code` | Authorization Code Flow |
| scope | `openid profile email` | 请求的 scope |
| automaticSilentRenew | `true` | 静默刷新 access_token |

**已知限制**：Keycloak URL 硬编码为 `localhost:28080`，生产环境需通过环境变量注入。

---

## 4. M3: 数据层 Hooks

### 4.1 useSkills.ts — TanStack Query Hooks

| Hook 名 | Query Key | 调用函数 | staleTime | 其他配置 |
|---------|-----------|---------|-----------|---------|
| `useSkillList(params)` | `["skills", params]` | `fetchSkills` | 30s | `keepPreviousData` |
| `useSkillDetail(name)` | `["skill", name]` | `fetchSkillDetail` | 60s | `enabled: !!name` |
| `useStatsTop(limit)` | `["stats-top", limit]` | `fetchStatsTop` | 60s | — |
| `useVersionDetail(name, ver)` | `["version-detail", name, ver]` | `fetchVersionDetail` | 60s | `enabled: !!name && !!ver` |
| `useDependencyTree(name, ver)` | `["dep-tree", name, ver]` | `fetchDependencyTree` | 60s | `enabled: !!name && !!ver` |

### 4.2 useSearch.ts — Debounce Hook

```typescript
useDebouncedValue<T>(value: T, delay = 300): T
```

- 使用 `useState` + `useEffect` + `setTimeout` 实现
- `useRef` 管理 timer，清理上一次 timeout
- 默认 delay 300ms

---

## 5. M4: Layout 组件

### 职责

| 区域 | 功能 |
|------|------|
| Logo 区 | SkillHub 品牌标识 + Link to "/" |
| 搜索区 | Ant Input + Search icon，值同步到 URL `?q=` |
| 用户区 | 未登录: LOGIN 按钮；已登录: Avatar + 用户名 + Dropdown(角色 + LOGOUT) |
| 内容区 | `<Outlet />` 渲染子路由页面 |

### 搜索流（状态流转）

```
用户输入 → handleSearchChange → setSearchParams({q: val})
  → URL 变更 → Marketplace 读取 searchParams.get('q')
    → useDebouncedValue(queryFromUrl, 300) → debouncedQuery
      → useSkillList({q: debouncedQuery, ...}) → API 请求
```

### 认证流

```
未登录 → 点击 LOGIN → auth.signinRedirect()
  → 跳转 Keycloak 登录页 → 输入凭证 → 回调到 redirect_uri
    → react-oidc-context 解析 code → 获取 access_token
      → auth.isAuthenticated=true → 显示 Avatar + username

已登录 → 点击 Dropdown → LOGOUT → auth.signoutRedirect()
  → 跳转 Keycloak 登出 → 回调到 post_logout_redirect_uri
```

### 角色提取逻辑

```typescript
const roles = (user?.profile as Record<string, unknown>)?.realm_access as { roles?: string[] };
const primaryRole = roles?.roles?.find(r => r !== 'VIEWER') ?? roles?.roles?.[0] ?? '';
```

优先显示非 VIEWER 角色（如 ADMIN / PUBLISHER），fallback 到第一个角色或空字符串。

---

## 6. M5: Marketplace 页面

### 组件状态

| 状态 | 类型 | 初始值 | 来源 |
|------|------|--------|------|
| `queryFromUrl` | `string` | `''` | URL searchParams `q` |
| `activeCategory` | `string` | `'all'` | 本地 state |
| `sortField` | `SortField` | `'downloads'` | 本地 state |
| `page` | `number` | `1` | 本地 state |
| `debouncedQuery` | `string` | `''` | useDebouncedValue(queryFromUrl) |

### API 调用参数构造

```typescript
const params: SearchParams = { page, size: 20, sort: sortField, order: 'desc' };
if (debouncedQuery) params.q = debouncedQuery;
if (activeCategory !== 'all') params.tags = activeCategory;
```

### 视觉布局

```
┌──────────────────────────────────────────────┐
│  HEADER: Logo | SearchBar | Login/User       │
├────────┬─────────────────────────────────────┤
│ CATE-  │ [TOTAL SKILLS: N] [PAGE: X/Y]      │
│ GORIES│                                      │
│        │ TRENDING SKILLS  [DL] [UPD] [NAME]  │
│ • ALL  │ ┌──────┐ ┌──────┐ ┌──────┐         │
│ • CODE │ │Card 1│ │Card 2│ │Card 3│         │
│ • OPS  │ └──────┘ └──────┘ └──────┘         │
│ • ARCH │ ┌──────┐ ┌──────┐                   │
│ • TEST │ │Card 4│ │Card 5│                   │
│ • DOCS │ └──────┘ └──────┘                   │
│        │       [< 1  2  3  4 >]              │
└────────┴─────────────────────────────────────┘
```

### 分类定义

| ID | 标签 | 图标 |
|----|------|------|
| `all` | ALL SKILLS | Box |
| `code-quality` | CODE QUALITY | Shield |
| `devops` | DEVOPS & CI/CD | Terminal |
| `architecture` | ARCHITECTURE | GitBranch |
| `testing` | TESTING | Zap |
| `documentation` | DOCUMENTATION | Code |

### 动画

- 使用 `framer-motion` 的 `containerVariants` / `itemVariants`
- staggerChildren: 0.05s
- 每次查询参数变更重新触发动画 (key 切换)

---

## 7. M6 + M7: 应用入口与路由

### Provider 嵌套（由外到内）

```
StrictMode
  └─ AuthProvider (react-oidc-context, oidcConfig)
       └─ QueryClientProvider (queryClient)
            └─ ConfigProvider (Ant Design 5 dark theme)
                 └─ App
                      └─ BrowserRouter
                           └─ Routes
                                └─ Route "/" → AppLayout
                                     ├─ index → Marketplace
                                     └─ "skills/:id" → SkillDetail
```

### Ant Design 主题 Token

| Token | 值 | 说明 |
|-------|-----|------|
| colorPrimary | `#00F0FF` | 品牌色 (Cyan) |
| colorBgBase | `#050505` | 背景基色 |
| colorBgContainer | `#0A0A0A` | 容器背景 |
| colorBorder | `#222225` | 边框色 |
| fontFamily | `'JetBrains Mono', monospace` | 等宽字体 |
| borderRadius | `0` | 直角风格 |

### Vite Proxy 配置

```typescript
proxy: { "/api": { target: "http://localhost:8100", changeOrigin: true } }
```

前端 `/api/*` 请求转发到后端 `:8100`，解决开发环境 CORS 问题。
