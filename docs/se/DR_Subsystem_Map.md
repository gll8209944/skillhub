# SkillHub — DR → 子系统映射表

> 自动生成自 `docs/se/Master_RTM.json`，最后更新：2026-03-23
>
> 本文档用于继续拆解 DS 时快速确认：每条 DR/NFR 涉及哪些子系统、已有哪几个 DS，以及新增的 `PRD v1.1` 增量需求落到了哪里。

---

## 子系统编码速查

| 编码 | 子系统名称 | 技术栈 |
|------|-----------|--------|
| SS-API | 后端 API 服务 | FastAPI + SQLAlchemy 2.0 |
| SS-CLI | CLI 工具 | Click + Rich (Python) |
| SS-WEB | Web 前端 | React 19 + Ant Design 5 + Vite 6 |
| SS-PKG | 包格式与兼容层 | Python tarfile + hashlib |
| SS-DEP | 依赖解析引擎 | Python DAG + semver |
| SS-AUTH | 认证与授权 | Keycloak 24.0 + PyJWT |
| SS-INFRA | 基础设施层 | PostgreSQL 16 + MinIO + Redis 7 |
| SS-QA | 测试与交付质量 | GitHub Actions + pytest + Markdown Gate |

---

## 1. 主表：DR | OR | 涉及子系统 | 对应 DS

| DR | OR | 涉及子系统 | 对应 DS |
|----|----|-----------|---------|
| US-101 | OR-1.1 | SS-API, SS-CLI, SS-PKG, SS-INFRA | DS-PKG-002, DS-PKG-003, DS-INFRA-001, DS-INFRA-003, DS-INFRA-004, DS-API-002, DS-API-003, DS-API-004, DS-API-006, DS-API-007, DS-INFRA-006, DS-CLI-009, DS-CLI-011, DS-CLI-012 |
| US-102 | OR-1.1 | SS-API, SS-CLI, SS-PKG, SS-INFRA | DS-PKG-002, DS-INFRA-001, DS-INFRA-004, DS-API-002, DS-API-003, DS-API-005, DS-API-006, DS-API-007, DS-PKG-004, DS-INFRA-006, DS-CLI-009, DS-CLI-011, DS-CLI-012 |
| US-103 | OR-1.1 | SS-PKG, SS-CLI | DS-PKG-001, DS-PKG-004, DS-CLI-008, DS-CLI-010 |
| US-201 | OR-2.1 | SS-API, SS-CLI, SS-INFRA | DS-INFRA-001, DS-INFRA-002, DS-INFRA-004, DS-API-002 |
| US-202 | OR-2.1 | SS-WEB, SS-API | - |
| US-203 | OR-2.1 | SS-WEB, SS-CLI, SS-API | - |
| US-301 | OR-2.1 | SS-CLI, SS-PKG, SS-API, SS-INFRA | - |
| US-304 | OR-2.1 | SS-CLI, SS-API | - |
| US-305 | OR-2.1 | SS-CLI | - |
| US-306 | OR-2.1 | SS-CLI | - |
| US-307 | OR-2.1 | SS-CLI, SS-API | - |
| US-302 | OR-3.1 | SS-CLI, SS-PKG | - |
| US-303 | OR-3.1 | SS-CLI | - |
| US-501 | OR-3.1 | SS-API, SS-INFRA | - |
| US-502 | OR-3.1 | SS-API | - |
| US-351 | OR-4.1 | SS-PKG, SS-API, SS-DEP, SS-INFRA | DS-DEP-001, DS-DEP-002, DS-DEP-003, DS-INFRA-001, DS-INFRA-004, DS-API-002 |
| US-352 | OR-4.1 | SS-CLI, SS-DEP, SS-API | - |
| US-353 | OR-4.1 | SS-CLI, SS-WEB, SS-DEP, SS-API | - |
| US-354 | OR-4.1 | SS-CLI, SS-DEP | - |
| US-355 | OR-4.1 | SS-DEP, SS-CLI, SS-API | - |
| US-601 | OR-5.1 | SS-CLI, SS-AUTH | DS-AUTH-001, DS-AUTH-002, DS-CLI-002, DS-CLI-003, DS-CLI-004, DS-AUTH-004, DS-CLI-005, DS-CLI-006, DS-CLI-007 |
| US-602 | OR-5.1 | SS-WEB, SS-AUTH | DS-AUTH-001, DS-AUTH-002 |
| US-603 | OR-5.1 | SS-AUTH, SS-API | DS-AUTH-003, DS-INFRA-001, DS-INFRA-004, DS-API-002 |
| US-701 | OR-6.1 | SS-API, SS-INFRA | DS-INFRA-001, DS-INFRA-004, DS-API-002 |
| US-702 | OR-6.1 | SS-WEB, SS-CLI, SS-API, SS-INFRA | - |
| US-702A | OR-6.2 | SS-API, SS-WEB, SS-INFRA | DS-API-008, DS-WEB-002, DS-INFRA-007 |
| US-702B | OR-6.2 | SS-API, SS-WEB, SS-AUTH | DS-API-009, DS-WEB-003, DS-AUTH-006 |
| US-701A | OR-6.2 | SS-API, SS-INFRA, SS-AUTH | DS-API-010, DS-INFRA-008, DS-AUTH-007 |
| NFR-ICR-001 | OR-7.1 | SS-QA | DS-QA-001 |
| NFR-PERF-001 | OR-7.1 | SS-WEB | DS-WEB-004 |
| NFR-TEST-001 | OR-7.1 | SS-QA, SS-CLI, SS-INFRA, SS-API | DS-QA-002, DS-CLI-013, DS-INFRA-009, DS-API-012 |
| NFR-SEC-001 | OR-7.1 | SS-QA, SS-AUTH, SS-API | DS-QA-003, DS-AUTH-005, DS-API-011 |

---

## 2. 按子系统查 DR：子系统 | 涉及 DR | 已有 DS

| 子系统 | 涉及 DR | 已有 DS |
|--------|---------|---------|
| SS-API | US-101, US-102, US-201, US-202, US-203, US-301, US-304, US-307, US-351, US-352, US-353, US-355, US-501, US-502, US-603, US-701, US-702, US-702A, US-702B, US-701A, NFR-TEST-001, NFR-SEC-001 | DS-API-001, DS-API-002, DS-API-003, DS-API-004, DS-API-005, DS-API-006, DS-API-007, DS-API-008, DS-API-009, DS-API-010, DS-API-011, DS-API-012 |
| SS-CLI | US-101, US-102, US-103, US-201, US-203, US-301, US-302, US-303, US-304, US-305, US-306, US-307, US-352, US-353, US-354, US-355, US-601, US-702, NFR-TEST-001 | DS-CLI-001, DS-CLI-002, DS-CLI-003, DS-CLI-004, DS-CLI-005, DS-CLI-006, DS-CLI-007, DS-CLI-008, DS-CLI-009, DS-CLI-010, DS-CLI-011, DS-CLI-012, DS-CLI-013 |
| SS-WEB | US-202, US-203, US-353, US-602, US-702, US-702A, US-702B, NFR-PERF-001 | DS-WEB-001, DS-WEB-002, DS-WEB-003, DS-WEB-004 |
| SS-PKG | US-101, US-102, US-103, US-301, US-302, US-351 | DS-PKG-001, DS-PKG-002, DS-PKG-003, DS-PKG-004 |
| SS-DEP | US-351, US-352, US-353, US-354, US-355 | DS-DEP-001, DS-DEP-002, DS-DEP-003 |
| SS-AUTH | US-601, US-602, US-603, US-702B, US-701A, NFR-SEC-001 | DS-AUTH-001, DS-AUTH-002, DS-AUTH-003, DS-AUTH-004, DS-AUTH-005, DS-AUTH-006, DS-AUTH-007 |
| SS-INFRA | US-101, US-102, US-201, US-301, US-351, US-501, US-701, US-702, US-702A, US-701A, NFR-TEST-001 | DS-INFRA-001, DS-INFRA-002, DS-INFRA-003, DS-INFRA-004, DS-INFRA-005, DS-INFRA-006, DS-INFRA-007, DS-INFRA-008, DS-INFRA-009 |
| SS-QA | NFR-ICR-001, NFR-TEST-001, NFR-SEC-001 | DS-QA-001, DS-QA-002, DS-QA-003 |

---

## 3. v1.1 增量需求重点视图

| DR/NFR | 来源 | 涉及子系统 | 对应 DS | 说明 |
|--------|------|-----------|---------|------|
| US-702A | PRD v1.1 / RCT-W4-001 | SS-API, SS-WEB, SS-INFRA | DS-API-008, DS-WEB-002, DS-INFRA-007 | 下载趋势时间序列 API 与前端真实趋势接入 |
| US-702B | PRD v1.1 / RCT-W4-002 | SS-API, SS-WEB, SS-AUTH | DS-API-009, DS-WEB-003, DS-AUTH-006 | `owner=me` 过滤、JWT 用户解析与个人仪表盘“我的 Skill” |
| US-701A | PRD v1.1 / RCT-W4-006 | SS-API, SS-INFRA, SS-AUTH | DS-API-010, DS-INFRA-008, DS-AUTH-007 | `download_logs` HTTP API 入口与内部调用身份模型 |
| NFR-ICR-001 | PRD v1.1 / RCT-W4-003 | SS-QA | DS-QA-001 | DOC-ICR 模板与 Gate 7 强制校验 |
| NFR-PERF-001 | PRD v1.1 / RCT-W4-004 | SS-WEB | DS-WEB-004 | 图表与动画库懒加载 / code splitting |
| NFR-TEST-001 | PRD v1.1 / RCT-W4-005 | SS-QA, SS-CLI, SS-INFRA, SS-API | DS-QA-002, DS-CLI-013, DS-INFRA-009, DS-API-012 | CLI 真实链路 E2E 自动化与测试可观测断言 |
| NFR-SEC-001 | PRD v1.1 / RCT-W4-007 | SS-QA, SS-AUTH, SS-API | DS-QA-003, DS-AUTH-005, DS-API-011 | RBAC 越权 E2E 测试 |

---

## 4. 影响分析（v1.1 增量）

| DS | 子系统 | 影响模块/方向 | 需更新的验证对象 |
|----|--------|--------------|-----------------|
| DS-API-008 | SS-API | 统计聚合 API、DTO、权限过滤 | API UT/IT、统计页联调 |
| DS-WEB-002 | SS-WEB | StatsPanel 查询与图表数据源 | 前端 UT、build、页面验收 |
| DS-INFRA-007 | SS-INFRA | `download_logs` 聚合查询、索引 | SQL/Repository IT |
| DS-API-009 | SS-API | Skill 列表 owner 过滤 | API UT/IT、鉴权回归 |
| DS-WEB-003 | SS-WEB | 个人仪表盘“我的 Skill”区块 | 前端 UT、空态/登录态验收 |
| DS-API-010 | SS-API | 下载事件记录入口 | API UT/IT、审计回归 |
| DS-INFRA-008 | SS-INFRA | `download_logs` 持久化适配 | 数据持久化 IT |
| DS-AUTH-006 | SS-AUTH | `owner=me` 当前用户身份解析 | 鉴权回归、身份映射校验 |
| DS-AUTH-007 | SS-AUTH | 内部写入口服务账号/作用域模型 | 安全回归、内部调用鉴权 |
| DS-QA-001 | SS-QA | DOC-ICR 模板/Gate 7 | 流水线检查、文档抽检 |
| DS-WEB-004 | SS-WEB | 动态导入、路由分块 | 构建日志、包体积对比 |
| DS-QA-002 | SS-QA | CLI E2E 工作流 | CI 执行结果、日志归档 |
| DS-CLI-013 | SS-CLI | CLI E2E 夹具、命令断言 | E2E 测试 |
| DS-INFRA-009 | SS-INFRA | Compose 测试栈与健康检查 | CI / 本地复现 |
| DS-QA-003 | SS-QA | RBAC 越权场景矩阵 | E2E 测试 |
| DS-AUTH-005 | SS-AUTH | 角色夹具与 token 预置 | E2E 测试 |
| DS-API-011 | SS-API | 拒绝路径无副作用保护 | 安全回归 |
| DS-API-012 | SS-API | CLI E2E / RBAC E2E 测试可观测断言 | E2E 测试、日志归档 |

---

## 5. 变更日志

| 日期 | 变更 | 影响范围 |
|------|------|---------|
| 2026-03-23 | 同步 `PRD_SkillHub_v1.1.md`，新增 OR-6.2、OR-7.1 及 7 条增量 DR/NFR | `Master_RTM.json`, `DR_Subsystem_Map.md` |
| 2026-03-23 | 新增 `SS-QA` 子系统与 14 条 W5 DS | 统计增强、质量门禁、CLI E2E、安全回归 |
| 2026-03-23 | 架构设计 V1.1 评审闭环后同步 SS-AUTH / SS-API 映射补齐 | `US-702B`, `US-701A`, `NFR-TEST-001` 追溯修正 |
