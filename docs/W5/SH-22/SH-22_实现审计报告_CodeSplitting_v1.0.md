# SH-22 — 实现审计报告（Code Splitting）

**版本**: v1.0  
**Must-fix**: 0  

## Adoption Status

| 维度 | 状态 |
|------|------|
| lazy 路由（Stats/Detail/MySkills/…） | ✅ `App.tsx` |
| Suspense + Skeleton | ✅ `PageSkeleton` |
| ErrorBoundary | ✅ `RouteErrorBoundary` |
| 首页与 framer-motion 解耦 | ✅ `MarketplaceMotionGrid` lazy |
| Vite manualChunks（recharts/motion） | ✅ |
| 禁止首页 modulepreload 重型 vendor | ✅ `modulePreload.resolveDependencies` |
| gzip 主入口 ↓ ≥15% | ✅ 513.68 → 222.88 kB gzip |

## 偏差（Should-fix）

- **Mock Marketplace**：Git 基线 `Marketplace.tsx` 为演示数据；若工作区存在 API 版首页，合并时需保留 `lazy(MarketplaceMotionGrid)` 模式。

## Remaining Work

- 可选：将 `antd` 再拆 vendor（当前主 chunk 仍 ~700kB raw）。
