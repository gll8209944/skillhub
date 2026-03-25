# Phase 5：v1.1 增量整改（Week 5）

> **Sprint**: W5
> **任务包**: SH-19 ~ SH-25
> **追溯基线**: `docs/skillhub/se/Master_RTM.json`（含 v1.1 增量 DR/NFR）
> **上级计划**: [`../README.md`](../README.md)
> **需求来源**: `docs/skillhub/PRD_SkillHub_v1.1.md` / `docs/skillhub/W4/W4_整改任务清单_v1.0.md`

## 阶段目标

补齐 W4 回顾中识别的 7 个关键缺口，使 SkillHub 从"核心流程已跑通"升级为"关键用户场景与工程质量闭环成立"。覆盖：

- **统计增强**：下载趋势时间序列 API + 统计页真实数据接入
- **个人视角**：`owner=me` 列表过滤 + 个人仪表盘"我的 Skill"
- **统计采集统一**：`download_logs` HTTP API 入口
- **前端性能**：重型依赖按需加载与路由级 code splitting
- **交付合规**：DOC-ICR 强制化 + Gate 7 校验
- **测试增强**：CLI 真实链路 E2E 自动化管道 + RBAC 越权 E2E 安全测试

## 技术栈（本阶段约束）

| 组件 | 版本 / 选型 |
|------|-------------|
| 后端 | FastAPI 0.115+ / SQLAlchemy 2.0 / Pydantic 2.0 |
| 前端 | React 19 / Ant Design 6.x / Vite 6 / TypeScript ~5.7 |
| 图表 | recharts 3.8+（懒加载） |
| 动画 | framer-motion 12.x（懒加载） |
| 认证 | Keycloak 24.0 / python-jose / oidc-client-ts |
| 测试 | pytest / pytest-asyncio / GitHub Actions |
| 质量 | ruff / mypy / DOC-ICR 模板 |

## 子系统映射

| 子系统 | 说明 | Phase 5 涉及任务 |
|--------|------|------------------|
| SS-API | 趋势 API、owner 过滤、download-logs 入口 | SH-19、SH-20、SH-21 |
| SS-WEB | 统计页真实数据、个人仪表盘、code splitting | SH-19、SH-20、SH-22 |
| SS-AUTH | owner=me 身份解析、download-logs 服务账号 | SH-20、SH-21 |
| SS-INFRA | 聚合查询索引、download_logs 持久化 | SH-19、SH-21 |
| SS-QA | DOC-ICR、CLI E2E、RBAC E2E | SH-23、SH-24、SH-25 |
| SS-CLI | CLI E2E 夹具与断言 | SH-24 |

## 任务列表

| ID | 标题 | 依赖 | 里程碑 | 优先级 | 状态 |
|----|------|------|:------:|:------:|:----:|
| [SH-19](./SH-19.md) | 下载趋势 API + 统计页真实数据接入 | SH-09 | M1 | P1 | ✅ |
| [SH-20](./SH-20.md) | owner=me 查询 + 个人仪表盘 | SH-07, SH-15 | M1 | P1 | ✅ |
| [SH-21](./SH-21.md) | download_logs 内部受控 HTTP API | SH-09 | M4 | P2 | ✅ |
| [SH-22](./SH-22.md) | 前端 Code Splitting 与性能优化 | SH-15, SH-17 | M3 | P2 | ✅ |
| [SH-23](./SH-23.md) | DOC-ICR 强制化与 Gate 7 校验 | — | M2 | P1 | ✅ |
| [SH-24](./SH-24.md) | CLI E2E 自动化测试管道 | SH-10~SH-14 | M3 | P2 | ✅ |
| [SH-25](./SH-25.md) | RBAC 越权 E2E 安全测试 | SH-07 | M2 | P2 | ✅ |

## 执行顺序与并行策略

```
SH-19 ──→ SH-20 ──→ SH-21     (统计 + 个人 + 下载 API，串行)
SH-22                           (前端独立，可与 SH-23 并行)
SH-23                           (流程/文档，独立可并行)
SH-24 ──→ SH-25               (E2E 测试基础设施，串行)
```

- **SH-19 / SH-20**：M1 最高优先级，功能可见性最高，建议最先执行
- **SH-22 / SH-23**：独立任务，可在任何时机并行插入
- **SH-24 / SH-25**：E2E 测试基础设施，建议在功能类任务完成后执行

## 阶段完成定义（Definition of Done）

- [x] SH-19：`GET /api/v1/stats/trends` 返回真实时间序列，统计页消费后端 API
- [x] SH-20：`GET /api/v1/skills?owner=me` 正确过滤，个人仪表盘展示"我的 Skill"
- [x] SH-21：`POST /api/v1/download-logs` 内部受控入口可用，复用现有持久化
- [x] SH-22：前端主入口 JS gzip 体积下降 ≥15%，recharts/framer-motion 懒加载
- [x] SH-23：DOC-ICR 模板已创建，Gate 7 校验逻辑已更新
- [x] SH-24：CLI E2E GitHub Actions workflow 可运行，覆盖登录+查询+安装主链路
- [x] SH-25：RBAC 越权 E2E ≥8 场景通过，401/403 区分 + 无副作用断言
- [x] 全部 7 个任务包的 Sprint 汇总 DOC-ICR 章节已具备（见 `docs/skillhub/W5/W5_实现与文档一致性检查报告_v1.0.md`；SH-23 自举校验）

> **Sprint 级 P8（已完成）**：`docs/skillhub/W5/W5_经验教训与改进建议_v1.0.md`、`W5_整改任务清单_v1.0.md`；RTM 快照 `docs/skillhub/se/Master_RTM_W5.json`。任务包级 LLR/RCT 见各 `SH-xx` 目录。

## 风险与注意事项

| 风险 | 影响 | 缓解 |
|------|------|------|
| 趋势 API 与现有统计口径不一致 | 图表失真 | 明确聚合口径 + 测试数据校验 |
| CLI E2E 在 CI 环境不稳定 | 阻塞交付 | 最小化环境依赖 + 本地复现脚本 |
| Code splitting 引入加载抖动 | 体验下降 | Skeleton/loading + 分块边界控制 |
| RBAC E2E 角色准备复杂 | 维护成本 | 固化测试用户/角色夹具 |
