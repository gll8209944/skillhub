# SH-22 — DS 快照（NFR-PERF-001）

**版本**: v1.0  

## DS-WEB-004（SS-WEB）

- **需求**: 路由级代码分割；`recharts` / `framer-motion` 按需进入独立 chunk；首屏 gzip 主入口较基线下降 ≥15%。
- **约束**: lazy 需 default export；Suspense 提供 Skeleton；lazy 失败需 ErrorBoundary。

## 追溯

- DR: NFR-PERF-001  
- EP: `execution-plans/skillhub-mvp/phase-5-v1.1-remediation/SH-22.md`
