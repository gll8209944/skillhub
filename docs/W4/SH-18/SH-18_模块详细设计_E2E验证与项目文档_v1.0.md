# SH-18 模块详细设计 — 端到端验证 + 项目文档

**任务包**: SH-18 | **Sprint**: W4 | **版本**: v1.0

---

## 1. E2E 验证矩阵 (DS-E2E-001)

### CLI 验证链路
```
skillhub init test-skill → skill.json 生成
skillhub publish → 上传成功
skillhub search test → 搜索结果含 test-skill
skillhub install test-skill → 安装成功
skillhub list → 列出 test-skill
skillhub info test-skill → 显示详情
skillhub update test-skill → 更新检测
skillhub uninstall test-skill → 卸载成功
```

### Web 验证链路
```
/ → Marketplace 页面加载
/stats → 统计面板加载
/marketplace-json → JSON 预览
/claude-code → 集成指引
/skills/{name} → 详情页 + 版本切换 + 依赖图
```

### API 性能采样
```
curl -w "%{time_total}" /api/v1/skills → < 500ms
curl -w "%{time_total}" /api/v1/skills?q=demo → < 200ms
curl -w "%{time_total}" /api/v1/marketplace.json → < 500ms
```

## 2. 项目文档 (DS-E2E-002)

### README.md 结构
- Project Overview
- Quick Start (Docker + Backend + Frontend + CLI)
- Architecture (子系统图)
- API Reference (核心端点)
- Contributing Guide

### CHANGELOG.md
- W1~W4 按 Sprint 分组记录
- 遵循 Keep a Changelog 格式

## 3. DR 追溯验证 (DS-E2E-003)

逐条对照 Feature-Traceability.md 中 25 条 DR，
标注验收路径和通过状态。
