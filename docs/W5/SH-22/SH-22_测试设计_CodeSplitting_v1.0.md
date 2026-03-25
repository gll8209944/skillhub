# SH-22 — 测试设计

**版本**: v1.0  

| ID | 方法 | 期望 |
|----|------|------|
| TC-22-01 | `pnpm build` 日志 | 存在 `vendor-recharts-*.js` |
| TC-22-02 | 对比 build gzip | 新主入口 `index-*.js` gzip < 基线 × 0.85 |
| TC-22-03 | `dist/index.html` + curl `/` | 无 `recharts` / `vendor-recharts` 的 modulepreload |
| TC-22-04 | 构建产物 | `StatsPanel-*.js` 或共享路径引用 `vendor-recharts` |
| TC-22-05 | 人工 / E2E | 慢网 Suspense 显示 Spin（路由与首页 grid） |
| TC-22-06 | 构建产物 | `vendor-framer-motion-*.js` 独立；首页经 lazy 子 chunk 拉取 motion |
