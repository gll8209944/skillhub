# SH-22 — 模块详细设计（Code Splitting）

**版本**: v1.0  

## 路由层

| 文件 | 变更 |
|------|------|
| `App.tsx` | `React.lazy` 加载 `SkillDetail`、`StatsPanel`、`MySkills`、`MarketplaceJsonPage`、`ClaudeCodeGuide`；`Suspense` + `PageSkeleton` |
| `Marketplace.tsx` | `lazy(() => import('./MarketplaceMotionGrid'))` + `Suspense` + `Spin`，首屏不静态依赖 `framer-motion` |

## 公共组件

| 组件 | 职责 |
|------|------|
| `PageSkeleton.tsx` | 路由级 fallback |
| `RouteErrorBoundary.tsx` | lazy/渲染异常兜底 |

## 构建

- `vite.config.ts`：`manualChunks` 分离 `vendor-recharts`、`vendor-framer-motion`；`modulePreload.resolveDependencies` 过滤上述 chunk，避免首页 `<link rel="modulepreload">` 误拉取。
