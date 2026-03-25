# Changelog

All notable changes to the SkillHub project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Docs — W5 Sprint 收口（P8）
- Sprint 级回顾：`docs/W5/W5_经验教训与改进建议_v1.0.md`、`W5_整改任务清单_v1.0.md`
- RTM 基线快照：`docs/se/Master_RTM_W5.json`

### Added — W5 v1.1 整改（SH-19）

#### SH-21: download_logs 内部受控 HTTP API
- `POST /api/v1/download-logs`：成功 **201** + `{ skill_name, version }`；未知技能 **404**；**422** 校验失败
- `StatsService.record_download` 返回 `bool`；`RecordDownloadResponse` schema
- `tests/integration/test_rbac_e2e.py`：TC-21-03/04/05；TC-25-10 与 SH-21 AC 对齐为 201

#### SH-22: 前端 Code Splitting 与性能优化
- `React.lazy` + `Suspense` + `RouteErrorBoundary`：`SkillDetail`、`StatsPanel`、`MySkills`、`MarketplaceJsonPage`、`ClaudeCodeGuide` 路由级分包
- `MarketplaceMotionGrid`：`framer-motion` 与首页主文件分离并按需加载
- Vite：`manualChunks` 拆分 `recharts` / `framer-motion`；`modulePreload.resolveDependencies` 避免首页误 preload 重型 vendor
- 主入口 JS gzip 由 ~514 kB 降至 ~223 kB（>15% 降幅，见 SH-22 TVS）

#### SH-24: CLI E2E 自动化测试管道
- `.github/workflows/cli-e2e.yml`：Compose + Alembic + uvicorn + `pytest tests/e2e`
- `skillhub/scripts/e2e/run.sh`、`skillhub/Makefile`（`make e2e`）
- `skillhub/tests/e2e/test_cli_real_stack.py`：ROPC mock token、`whoami` / `search` / `info` / `install` 子进程断言
- `skillhub/pyproject.toml`：`e2e` pytest marker；默认全量测试 3 skipped，不强制本机 Docker

#### SH-23: DOC-ICR 强制化与 Gate 7 校验
- `docs/templates/DOC-ICR_模板_v1.0.md`：实现一致性检查五节模板
- `tools/check_doc_icr.py`：校验 Sprint 汇总 `## SH-xx` 章节或 `--standalone` 单包 ICR 标题
- `.cursor/skills/pipeline-orchestrator/SKILL.md`：Gate 7 明确 DOC-ICR 强制 + 脚本 exit code
- `skillhub/tests/unit/test_doc_icr_gate.py`：TC-23-03/04 回归
- 扩充 `W5_实现与文档一致性检查报告` 与 `SH-19_实现一致性检查报告` 五节结构
- 修复 `stats.record_download_log` 依赖参数顺序（消除 SyntaxError，保证 RBAC 依赖生效）

#### SH-25: RBAC 越权 E2E 安全测试
- `POST /api/v1/download-logs`：`RecordDownloadRequest`，`require_role(DEVELOPER)`，**201**（与 SH-21 对齐）
- 文档：`docs/W5/SH-25/*` 中 DS/接口/TRM/TVS/测试设计 与 **201 / 422 / 404** 语义一致
- `tests/integration/test_rbac_e2e.py`：11 条 RBAC/无副作用场景（VIEWER / DEVELOPER / TEAM_LEAD / ADMIN + 匿名）
- `.github/workflows/skillhub-rbac-e2e.yml`：Nightly、手动、`skillhub-v*` 标签触发；`-vv` + `--log-cli-level=INFO`

#### SH-20: owner=me + 个人仪表盘
- `GET /api/v1/skills?owner=me`：JWT `sub` → `users.keycloak_sub` → 按 `skills.author_id` 过滤；非法 `owner` → 400
- 创建 Skill 时 `ensure_from_principal` 写入 `author_id`
- Web：`/my-skills`（MySkills）、Layout 入口 MY SKILLS / STATS；`fetchSkills` 支持 `owner=me`

#### SH-19: 下载趋势 API + 统计页真实数据接入
- `GET /api/v1/stats/trends`：按 UTC 日历日聚合 `download_logs`，Query `days`（默认 30，1–365），需认证
- `StatsService.get_download_trends`：PostgreSQL/SQLite 兼容的 `func.date` 聚合；`record_download` 失效 `stats:trends:*` 缓存
- Alembic：`download_logs(downloaded_at)` 单列索引
- Web：`StatsPanel` + `useStatsTrends` / `fetchStatsTrends` 接入真实 API；集成测补充 DEVELOPER 身份覆盖

### Added — W1 基础设施与脚手架（SH-01 ~ SH-04）

#### SH-01: Monorepo 项目骨架
- `skillhub-pkg` 子包：SkillManifest Pydantic schema、tar.gz 打包/解包工具、SHA-256 校验
- `skillhub-dep` 子包：DAG 拓扑排序与循环检测、Semver 版本约束匹配、依赖解析器编排
- DDD 分层目录（domain / application / infrastructure）补全
- 根 README.md 含项目简介与开发环境搭建

#### SH-02: Docker Compose 基础设施
- Docker Compose 4 服务：PostgreSQL 16 (25432)、Redis 7 (26379)、MinIO (29000/29001)、Keycloak 24 (28080)
- MinIO `skillhub-packages` bucket 自动创建（FastAPI lifespan hook）

#### SH-03: 数据模型与 Alembic 迁移
- 6 张核心表 SQLAlchemy 2.0 ORM 模型：skills、skill_versions、skill_dependencies、users、download_logs、tags + skill_tags 关联表
- `search_vector` TSVECTOR 列 + GIN 索引
- Alembic 迁移基线（7 表 + 10 索引）

#### SH-04: Keycloak Realm + 健康检查
- 聚合 `/api/v1/health` 端点：并行探测 PG、Redis、MinIO、Keycloak（asyncio.gather）
- Keycloak `skillhub` Realm：3 客户端 + 4 角色 + VIEWER 默认角色 + 2 测试用户
- 单元测试 26 个，覆盖率 88%

### W1 文档产出
- 系统工程文档：DS 快照、模块详细设计、接口规范、测试设计、开发计划
- 评审报告：P4 详细设计评审（Must-fix=0）
- 联调运行手册、成果物清单、联调验证总结
- Master_RTM.json 更新：19 条 DS + DR→DS 映射

### Added — W2 后端 API 与依赖引擎（SH-05 ~ SH-09）

#### SH-05: Skill CRUD + 版本管理 API
- `api/v1/skills.py` + `api/v1/versions.py`：Skill 创建/读取/更新 + 版本发布（multipart tar.gz 上传）
- `services/skill_service.py`：应用服务层，事务编排 Skill 与版本 CRUD
- `repositories/skill_repo.py`：SQLAlchemy 数据访问层
- `schemas/skill.py` + `schemas/version.py`：Pydantic v2 DTO 定义
- `pkg/application/upload_validator.py`：tar.gz 上传校验管道（格式 + skill.json + SHA256）
- `core/exceptions.py`：统一异常体系（SkillAlreadyExists / VersionConflict / InvalidPackage 等）
- 37 测试（25 UT + 12 IT），L1 联调 8 curl PASS

#### SH-06: MinIO 存储 + 全文搜索
- `core/storage.py`：MinIO 对象存储适配器（presigned URL 下载）
- `core/cache.py`：Redis 缓存层（排行榜 + TTL 缓存）
- 列表分页/排序/标签过滤 + `tsvector` 全文搜索
- 19 测试（9 UT + 10 IT），L1 联调 6 curl PASS

#### SH-07: JWT 认证中间件 + RBAC
- `auth/` 模块：JWKSProvider、JWTValidator、`require_role()` 依赖注入
- `middleware/request_id.py`：X-Request-ID 中间件（客户端传入或服务端生成）
- 四级 RBAC 模型：ADMIN / TEAM_LEAD / DEVELOPER / VIEWER
- 29 UT，L1 联调 3 curl PASS

#### SH-08: 依赖解析引擎
- `dep/domain/dag.py`：DAG 拓扑排序 + Kahn 算法循环检测
- `dep/domain/semver_utils.py`：semver 版本约束匹配（^/~/>=/<）
- `dep/domain/constraints.py`：约束求解器
- `dep/application/resolver.py`：依赖解析编排（RegistryPort 抽象）
- 32 UT，L2 联调（纯域逻辑，HTTP 链路通过 SH-09 验证）

#### SH-09: 依赖/Marketplace API + 下载统计
- `api/v1/resolve.py`：`POST /resolve`（批量依赖解析 → 安装顺序）
- `api/v1/marketplace.py`：`GET /marketplace.json`（Anthropic schema 兼容）
- `api/v1/stats.py`：`GET /stats/top`（下载排行榜）
- `dep/infrastructure/db_registry.py`：数据库注册表适配器（实现 RegistryPort）
- 反向依赖 + 依赖树查询端点
- 17 测试（11 UT + 6 IT），L1 联调 11 curl PASS

### W2 质量指标
- 全量测试：152 passed, 0 failed
- 代码覆盖率：90%
- 联调级别：4 × L1 + 1 × L2
- 代码审查：5 × Approved (Critical = 0)
- 新增 DS：6 条（DS-API-004~007, DS-PKG-004, DS-INFRA-006）
- RTM 基线快照：`docs/se/Master_RTM_W2.json`

### Added — W4 Web 前端与集成（SH-15）

#### SH-15: Marketplace 首页 + OIDC 登录
- `web/src/api/types.ts` + `client.ts`：TypeScript API 类型定义与 fetch 客户端，对齐后端 Pydantic Schema
- `web/src/hooks/useSkills.ts`：TanStack Query hooks（列表/详情/统计），`keepPreviousData` 分页体验优化
- `web/src/hooks/useSearch.ts`：300ms debounce hook，搜索输入防抖
- `web/src/auth/oidc-config.ts`：Keycloak OIDC 配置（`skillhub-web` 公共客户端，PKCE S256）
- `web/src/main.tsx`：接入 `AuthProvider` + `QueryClientProvider`
- `web/src/pages/Marketplace.tsx`：Mock 数据替换为 TanStack Query API 调用；分类筛选、排序（downloads/updated/name）、标签点击筛选、分页器
- `web/src/components/Layout.tsx`：搜索框联动 URL searchParams + OIDC 登录/登出 + 用户头像与角色显示
- 新增依赖：`@tanstack/react-query` 5.94、`oidc-client-ts` 3.5、`react-oidc-context` 3.3

#### SH-16: Skill 详情页 + 依赖关系图
- `web/src/pages/SkillDetail.tsx`：全量重写，Mock 数据替换为 useSkillDetail / useVersionDetail / useDependencyTree 真实 API
- 版本选择器（Ant Design `<Select>`），切换版本联动更新依赖列表和依赖树
- 面包屑导航：HOME / CATEGORY / SKILL_NAME，带路由跳转
- ReactMarkdown + remark-gfm 渲染 README（自定义 CodeBlock 组件匹配 cyberpunk 主题）
- 递归 TreeNodeView 组件：依赖树可视化，支持折叠/展开 + 节点可点击跳转
- 右侧 sidebar：安装命令复制（`skillhub install name@version`）、下载趋势图、元信息
- 新增类型：`DependencyInfo`、`VersionDetailResponse`、`DependencyTreeNode`（含 dependencies/optional_dependencies/cycle）

#### SH-17: 统计面板 + Claude Code 原生集成
- `web/src/pages/StatsPanel.tsx`：下载统计仪表盘，30 天折线图、分类分布饼图、Agent 分布柱状图、Top 20 排行表
- `web/src/pages/MarketplaceJsonPage.tsx`：marketplace.json JSON 格式化预览 + URL/内容复制
- `web/src/pages/ClaudeCodeGuide.tsx`：Claude Code 集成 3 步指引 + Cursor vs Claude Code 对比表
- `web/src/api/client.ts`：429 限流处理（RateLimitError）+ `fetchMarketplaceJson()`
- `web/src/main.tsx`：QueryClient retry 配置（RateLimitError 自动重试 3 次）
- 新增路由：`/stats`、`/marketplace-json`、`/claude-code`
- 新增类型：`MarketplaceSkill`、`MarketplaceResponse`

### W4 质量指标
- 前端构建：`tsc --noEmit` + `pnpm build` 全部通过
- 联调级别：3 × L1
- AC 通过率：SH-15 11/11, SH-16 9/9, SH-17 8/8 = 28/28 (100%)
- 新增 DS：11 条（DS-WEB-MARKET/AUTH/DETAIL/STATS/MPJSON/CLAUDE/HTTP）
