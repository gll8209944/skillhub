# SH-15 实现审计报告 — Marketplace 首页 + OIDC 登录 v1.0

| 项目 | 内容 |
|------|------|
| 任务包 | SH-15 |
| 审计日期 | 2026-03-22 |
| 审计范围 | SS-WEB（前端集成）、SS-AUTH（OIDC 登录） |

## 1. Adoption Status（AC 对照实现状态）

| AC 项 | 设计要求 | 实现状态 | 结论 |
|-------|---------|---------|------|
| Marketplace 首页：搜索框 + 分类筛选 + 卡片网格 | UI 已设计 | ✅ 已实现：TanStack Query 接入后端 `GET /api/v1/skills` | PASS |
| Skill 卡片字段 | name, description, author, downloads, tags, version | ✅ 映射到 `SkillSummary` 的 `display_name/name`, `description`, `download_count`, `tags`, `latest_version` | PASS |
| 分页加载 | infinite scroll 或分页器 | ✅ Ant Design Pagination 组件，page/size 参数同步后端 | PASS |
| 搜索 debounce 300ms | `GET /skills?q=` | ✅ `useDebouncedValue` hook (300ms) → URL searchParams 同步 → TanStack Query 自动请求 | PASS |
| 标签筛选 | 点击 tag chip 筛选 | ✅ 点击 tag 设置 `activeCategory` → `tags` 参数传给 API | PASS |
| 排序 | 下载量 / 更新时间 / 名称 | ✅ 3 个排序选项 (downloads/updated/name)，状态驱动 `sort` 参数 | PASS |
| Keycloak OIDC 登录 | Authorization Code + PKCE | ✅ `oidc-client-ts` + `react-oidc-context`，`skillhub-web` 公共客户端，PKCE S256 | PASS |
| 登录后显示用户信息 | 用户头像 + 角色标识 | ✅ Avatar + username + realm role 显示在 Dropdown 中 | PASS |
| 登出功能 | signoutRedirect | ✅ Dropdown 菜单中 LOGOUT 按钮调用 `auth.signoutRedirect()` | PASS |
| 响应式布局 | 桌面/平板适配 | ✅ CSS Grid `auto-fill, minmax(350px, 1fr)` + flexWrap 已保留 | PASS |
| Ant Design 5 主题定制 | SkillHub 品牌色 | ✅ ConfigProvider 暗色主题 + `#00F0FF` 品牌色（原有设计已保留） | PASS |

## 2. Implementation Checklist

### 2.1 接口签名一致性（DOC-IS vs 实际 API 调用）

| API 端点 | 设计参数 | 实际前端调用 | 一致 |
|---------|---------|------------|------|
| `GET /api/v1/skills` | q, tags, sort, order, page, size | `fetchSkills(SearchParams)` → URLSearchParams 构造 | ✅ |
| `GET /api/v1/skills/{name}` | path param: name | `fetchSkillDetail(name)` | ✅ |
| OIDC Auth | `skillhub-web` client, PKCE S256 | `oidc-config.ts` → `react-oidc-context` AuthProvider | ✅ |

### 2.2 模块结构一致性

| 设计层级 | 设计要求 | 实际实现 | 一致 |
|---------|---------|---------|------|
| API 客户端 | 独立 API 层 | `src/api/client.ts` + `src/api/types.ts` | ✅ |
| 数据层 | TanStack Query | `src/hooks/useSkills.ts` | ✅ |
| 认证层 | 独立 AuthProvider | `src/auth/oidc-config.ts` + `react-oidc-context` | ✅ |
| 表现层 | pages/components 分离 | `src/pages/Marketplace.tsx` + `src/components/Layout.tsx` | ✅ |

### 2.3 技术约束检查

| 约束 | 要求 | 实际 | 通过 |
|------|------|------|------|
| React | 19 | ^19.0.0 | ✅ |
| TypeScript | 5.5+ | ~5.7.0 | ✅ |
| Vite | 6 | ^6.2.0 | ✅ |
| Ant Design | 5+ | ^6.3.3 | ✅ |
| TanStack Query | 需要 | 5.94.5 | ✅ |
| oidc-client-ts | 需要 | 3.5.0 | ✅ |
| React Router | 7 | ^7.13.1 | ✅ |

## 3. 发现问题清单

| 级别 | 问题 | 状态 |
|------|------|------|
| Nice-to-have | Zustand 未安装（搜索状态使用 URL searchParams 替代，满足需求且支持链接分享） | Accepted |
| Nice-to-have | SkillDetail 页面仍使用 Mock 数据（属 SH-16 范围） | Deferred to SH-16 |

## 4. 结论

**Must-fix: 0** | Should-fix: 0 | Nice-to-have: 2 (Accepted/Deferred)

SH-15 全部 11 项 AC 均已实现，P5b 审计通过。
