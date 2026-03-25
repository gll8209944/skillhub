# Phase 4：Web 前端与集成验证（Week 4）

> **Sprint**: W4  
> **任务包**: SH-15 ~ SH-18  
> **追溯基线**: `docs/skillhub/se/Master_RTM.json`  
> **上级计划**: [`../README.md`](../README.md)

## 阶段目标

交付 SkillHub MVP 的 **Marketplace Web 应用** 与 **端到端集成验证**：基于 **React + Vite** 的 Skill 浏览与发现（搜索、分类、排序、分页）、**Keycloak OIDC 登录**（Authorization Code + PKCE）、**Skill 详情与依赖可视化**、**下载统计面板** 与 **Claude Code `marketplace.json` 集成说明**，并完成 **CLI + Web + 双 Agent** 的全链路验收及 **项目文档**（README、CHANGELOG、LICENSE、25 条 DR 交叉确认）。

## 技术栈（本阶段约束）

| 组件 | 版本 / 选型 |
|------|-------------|
| 运行时 / 框架 | React 19、TypeScript 5.5 |
| 构建 | Vite 6 |
| UI | Ant Design 5（SkillHub 品牌主题定制） |
| 数据与状态 | TanStack Query、Zustand |
| 路由 | React Router 7 |
| 认证 | oidc-client-ts（Authorization Code + PKCE，Keycloak） |
| 图表 | Recharts；依赖图可选用 D3.js 或 Recharts 树形布局 |
| Markdown | react-markdown + 语法高亮（详情页 README） |

## 子系统映射

| 子系统 | 说明 | Phase 4 涉及任务 |
|--------|------|------------------|
| SS-WEB | Marketplace 页面、组件、路由、主题 | SH-15、SH-16、SH-17 |
| SS-AUTH | OIDC 登录态、角色展示、受保护路由 | SH-15 |
| SS-API | 列表/详情/统计/marketplace 等 HTTP 消费 | SH-15、SH-16、SH-17 |
| （跨子系统） | E2E、性能、安全、文档 | SH-18 |

## 任务列表

| ID | 标题 | 依赖 | 状态 |
|----|------|------|:----:|
| [SH-15](./SH-15.md) | Marketplace 首页 + OIDC 登录 | SH-07 | ⬜ |
| [SH-16](./SH-16.md) | Skill 详情页 + 依赖关系图 | SH-09 | ⬜ |
| [SH-17](./SH-17.md) | 统计面板 + Claude Code 原生集成 | SH-09 | ⬜ |
| [SH-18](./SH-18.md) | 端到端验证 + 项目文档 | SH-14、SH-17 | ⬜ |

> **说明**: **SH-15** 依赖 Phase 2 的 **JWT/OIDC 与公开 API 契约（SH-07）**。**SH-16、SH-17** 依赖 **SH-09**（依赖图数据、统计、marketplace.json 等）。**SH-15** 与 **SH-16、SH-17** 可在 API 契约稳定后 **并行**推进。**SH-18** 须在 CLI 全命令（**SH-14**）与统计/集成页（**SH-17**）就绪后执行，用于 **25 条 DR** 全量交叉验证。

## 阶段完成定义（Definition of Done）

- [ ] Marketplace 首页满足 SH-15：搜索、筛选、排序、分页/无限滚动、Skill 卡片字段、OIDC 登录/登出、响应式与 Ant Design 主题
- [ ] Skill 详情与依赖图满足 SH-16：README 渲染、版本历史、安装命令复制、可点击依赖导航、版本切换刷新图、侧边栏与面包屑
- [ ] 统计与 Claude Code 集成说明满足 SH-17：Recharts 面板、排行榜、个人仪表盘、marketplace.json 预览、429 友好提示
- [ ] SH-18：完整 E2E（CLI + Web + 双 Agent + 依赖链）、性能与安全门槛、README/CHANGELOG/LICENSE、**25 DR 逐条确认**
- [ ] 本 Phase 关键页面具备 **自动化或半自动化测试**（见各任务 Test Cases）

## 风险与注意事项

- **OIDC 与 CORS**：Web 源、redirect URI 须在 Keycloak 与 FastAPI CORS 中一致配置，避免静默登录失败。
- **公开 vs 受保护路由**：与 SH-07 的 RBAC 矩阵对齐；未登录禁止 publish、VIEWER 禁止删除等须在 E2E 中固化。
- **依赖图数据量**：大图性能须考虑懒加载、折叠或深度限制，避免主线程阻塞。
- **marketplace.json**：与 Claude Code 消费格式变更时同步更新预览页与集成说明。
