# SkillHub — 技术选型方案

## Technology Stack Blueprint

**模块化单体 | Docker Compose 独立部署 | FastAPI + React + PostgreSQL**

| 文档版本 | 状态 | 创建日期 | 密级 |
|---------|------|---------|------|
| V1.0 | 初稿 | 2026-03-22 | 内部 |

| 版本 | 日期 | 修订内容 |
|------|------|---------|
| V1.0 | 2026-03-22 | 初稿：基于 PRD v1.0 和系统架构设计 V2.2 |

**关联文档**：

- 产品需求：`docs/PRD_SkillHub_v1.0.md`
- 系统架构设计：`docs/系统架构设计_SkillHub_v1.0.md`
- 追溯矩阵：`docs/se/Master_RTM.json`

---

## 目录

- 一、技术选型总览
- 二、前端技术选型
- 三、后端技术选型
- 四、存储中间件
- 五、文件与对象存储
- 六、认证授权
- 七、安全架构
- 八、可观测性与运维
- 九、参考开源项目
- 十、技术栈组合推荐
- 十一、技术风险与规避
- 十二、基础设施部署指南
- 十三、Phase 1 精简启动方案
- 十四、总结

---

# 一、技术选型总览

## 1.1 PRD 需求-技术映射表

| PRD 维度 | 萃取内容 | 技术影响 |
|---------|---------|---------|
| **用户角色与权限** | 4 级 RBAC（ADMIN/TEAM_LEAD/DEVELOPER/VIEWER），企业 SSO，Phase 3 多租户 | Keycloak OIDC + Device Auth Grant (CLI) + PKCE (Web) |
| **业务流程** | 线性流程（发布→搜索→安装），Phase 3 引入审批工作流 | Phase 1 无需工作流引擎，Service 层状态机即可 |
| **数据模型** | 关系型元数据（Skills/Versions/Users）+ JSONB 扩展字段 + 全文搜索 | PostgreSQL（tsvector + GIN），无图数据库需求 |
| **AI/智能化需求** | Phase 1 无 AI，Phase 4 引入 AI 推荐 | Phase 1 不选型 AI 组件 |
| **规则/约束** | semver 版本校验、循环依赖检测、包格式校验 | Python 标准库 graphlib + python-semver，无需规则引擎 |
| **文件/媒体** | Skill tar.gz 包（< 1MB）存储与下载 | MinIO (S3 兼容)，轻量对象存储 |
| **移动端需求** | 无移动端 App，Web 响应式适配即可 | Ant Design Grid 三级断点 |
| **集成需求** | Claude Code marketplace.json 兼容 + CLI 工具 | RESTful API + Anthropic Schema 输出 |
| **非功能需求** | API P95 < 500ms，搜索 < 200ms，可用性 ≥ 99.5% | Redis 缓存 + PG 索引 + Docker 健康检查 |
| **团队与预算** | 1-2 人开发，0 云资源预算（本地 Docker 部署） | 模块化单体 > 微服务；全开源 > 商业授权 |
| **国产化/信创** | 暂无信创要求，但提供备选 | 每层列出国产化替代方案 |

## 1.2 选型原则

| 原则 | 说明 | 优先级 |
|------|------|--------|
| **开源优先** | 全栈使用开源组件，零商业授权费用 | P0 |
| **容器化部署** | 所有组件通过 Docker Compose 编排，一键启动 | P0 |
| **生态成熟度** | 优先选择 GitHub Stars 10k+、有企业级落地案例的方案 | P0 |
| **渐进式复杂度** | Phase 1 最小技术栈启动，按需引入组件 | P0 |
| **语言生态对齐** | 后端 + CLI 统一 Python，前端 TypeScript，不超 2 种语言 | P1 |
| **与 AMR 生态一致** | 前端技术栈（React + Ant Design）与 AMR 项目保持一致 | P1 |
| **国产可控备选** | 每个关键组件提供国产化替代方案 | P2 |

## 1.3 架构全景图

```
┌─────────────────────────────────────────────────────────┐
│               接入层 (Access Layer)                       │
│  CLI Tool (Click+Rich) │ Web SPA (React 19) │ Claude Code │
├─────────────────────────────────────────────────────────┤
│          API 层 (FastAPI :8100)                           │
│  JWT 认证 · RBAC 鉴权 · 速率限制 · CORS · 统一错误处理   │
├─────────────────────────────────────────────────────────┤
│          业务服务层 (Services)                              │
│  SkillService · PackageService · SearchService ·          │
│  DependencyResolver · MarketplaceService · StatsService  │
├─────────────────────────────────────────────────────────┤
│          数据访问层 (Repositories)                          │
│  SQLAlchemy 2.0 async · MinIO S3 SDK · Redis async       │
├─────────────────────────────────────────────────────────┤
│          中间件层 (Middleware)                              │
│  Redis 7 (缓存+排行榜+限流) · MinIO (S3 对象存储)         │
├─────────────────────────────────────────────────────────┤
│          数据层 (Data Layer)                               │
│  PostgreSQL 16 (元数据+FTS tsvector+GIN)                  │
├─────────────────────────────────────────────────────────┤
│          认证层 (Auth Layer)                               │
│  Keycloak 24.0 (OIDC · RBAC · Device Auth Grant)         │
├─────────────────────────────────────────────────────────┤
│          基础设施层 (Infrastructure)                        │
│  Docker Compose · Nginx (生产) · structlog · Prometheus   │
└─────────────────────────────────────────────────────────┘
```

---

# 二、前端技术选型

## 2.1 核心框架

| 组件 | 选型 | 版本 | 备选 | 选型理由 |
|------|------|------|------|---------|
| **SPA 框架** | React | 19 | Vue 3, Svelte | 与 AMR 前端一致，团队技能复用；React 19 Server Actions 提升性能 |
| **构建工具** | Vite | 6 | Webpack 5, Turbopack | 极速 HMR，原生 ESM 支持，开发体验最佳 |
| **类型系统** | TypeScript | 5.5+ | — | 类型安全，IDE 智能提示，减少运行时错误 |
| **路由** | React Router | 7 | TanStack Router | 社区生态最成熟，嵌套路由 + Data API |
| **UI 组件库** | Ant Design | 5.x | Material UI, Arco Design | 企业级组件库，与 AMR 前端保持视觉一致 |
| **服务端状态** | TanStack Query (React Query) | 5.x | SWR, Apollo Client | 自动缓存/重试/失效，减少手写 loading/error 逻辑 |
| **客户端状态** | Zustand | 5.x | Redux Toolkit, Jotai | 轻量零样板，适合认证状态等小量全局状态 |

## 2.2 专项能力组件

| 能力需求 | 选型 | 用途 |
|---------|------|------|
| Markdown 渲染 | react-markdown + remark-gfm | Skill README 页面渲染 |
| 代码高亮 | rehype-highlight 或 Prism.js | README 中代码块语法高亮 |
| 数据图表 | @ant-design/charts | 下载趋势迷你图、版本分布饼图 |
| 依赖关系图 | @ant-design/charts (Graph) | Skill 依赖关系可视化（有向图） |
| 剪贴板 | navigator.clipboard API | 安装命令一键复制 |
| OIDC 客户端 | oidc-client-ts | Keycloak OIDC + PKCE 登录流程 |

## 2.3 前端工程化

| 工具 | 选型 | 说明 |
|------|------|------|
| 代码规范 | ESLint 9 (Flat Config) + Prettier | 统一代码风格，commit 前自动检查 |
| Git Hooks | husky + lint-staged | pre-commit 自动 lint |
| HTTP 客户端 | Axios 或 Fetch + 自定义封装 | JWT 自动注入、统一错误处理 |
| 环境变量 | Vite 内置 `import.meta.env` | `VITE_API_URL`、`VITE_KEYCLOAK_URL` |
| 包管理 | pnpm | 磁盘效率高，monorepo 友好 |

---

# 三、后端技术选型

## 3.1 核心框架（10 维加权打分矩阵）

### 候选方案

| 方案 | 框架 | 语言 | 生态定位 |
|------|------|------|---------|
| **A** | FastAPI | Python 3.11+ | 高性能异步 API 框架 |
| **B** | Django + DRF | Python 3.11+ | 全功能 Web 框架 |
| **C** | NestJS | TypeScript | Node.js 企业级框架 |

### 打分矩阵

| 维度 | 权重 | FastAPI | Django+DRF | NestJS |
|------|------|---------|-----------|--------|
| 功能契合度 | 25% | **5** — 原生 async、自动 OpenAPI、Pydantic 校验完美匹配 | 3 — 同步为主，需 ASGI 适配 | 4 — TypeScript 强类型，但需额外搜索适配 |
| 生态成熟度 | 15% | **5** — 78k+ Stars，社区活跃 | 5 — 81k+ Stars，最成熟 | 4 — 69k+ Stars |
| 性能与可扩展性 | 15% | **5** — Starlette 驱动，异步 I/O 吞吐领先 | 3 — 同步 WSGI 性能较低 | 4 — Node.js 单线程异步 |
| 运维复杂度 | 10% | **4** — 轻量单进程，uvicorn 即启动 | 4 — manage.py 工具丰富 | 4 — pm2 管理 |
| 学习成本 | 10% | **5** — 文档优秀，概念简洁 | 4 — 概念多但文档全面 | 3 — DI + 装饰器模式学习曲线 |
| 安全与合规 | 10% | **4** — 依赖 python-jose/PyJWT 手动集成 | 5 — 内置 CSRF、认证框架 | 4 — Passport.js 集成 |
| 许可协议 | 5% | **5** — MIT | 5 — BSD | 5 — MIT |
| 国产化替代 | 5% | 4 — 纯 Python，信创系统可运行 | 4 — 同上 | 3 — Node.js 信创支持较弱 |
| 长期维护 | 3% | **4** — Sebastián Ramírez 个人维护 + 社区 | 5 — Django Software Foundation | 4 — Kamil Myśliwiec + 公司 |
| 集成成本 | 2% | **5** — SQLAlchemy/Pydantic/MinIO SDK 均有 async 集成 | 4 — Django ORM 需适配 | 3 — TypeORM 与 PG FTS 集成较弱 |
| **加权总分** | — | **4.72** ✅推荐 | **3.92** | **3.77** |

### 决策

**选择 FastAPI 0.115+**。理由：
1. 原生 async/await 最契合包上传/下载的 I/O 密集场景
2. Pydantic v2 自动请求校验 + OpenAPI 3.1 文档生成，CLI/Web 可基于规范开发
3. CLI 和后端同为 Python 生态，SS-PKG 模块可直接共享
4. 性能远优于 Django DRF（Benchmark: FastAPI 约 Django DRF 的 3-5 倍 RPS）

## 3.2 后端配套组件

| 组件 | 选型 | 版本 | 备选 | 选型理由 |
|------|------|------|------|---------|
| **ORM** | SQLAlchemy 2.0 (async) | 2.0+ | Tortoise ORM, Peewee | 最成熟的 Python ORM，原生 async session，PG 特性全覆盖 |
| **数据库迁移** | Alembic | 1.13+ | Django migrations | SQLAlchemy 标配，auto-generate 迁移脚本 |
| **数据校验** | Pydantic | 2.0+ | marshmallow | FastAPI 原生集成，性能提升 5-50 倍（Rust 核心） |
| **配置管理** | Pydantic Settings | 2.0+ | python-dotenv | 环境变量 → 类型安全的 Python 对象，自动校验 |
| **HTTP 服务器** | Uvicorn | 0.30+ | Hypercorn, Gunicorn | ASGI 参考实现，libuv 事件循环 |
| **API 文档** | FastAPI 内置 Swagger/ReDoc | — | — | 自动生成 OpenAPI 3.1，零额外配置 |

## 3.3 CLI 工具技术栈

| 组件 | 选型 | 版本 | 备选 | 选型理由 |
|------|------|------|------|---------|
| **CLI 框架** | Click | 8.1+ | Typer, argparse | Python 生态最成熟的 CLI 框架，子命令、参数校验、自动帮助 |
| **终端美化** | Rich | 13.0+ | Colorama, Termcolor | 表格/树/进度条/语法高亮，企业级终端 UX |
| **HTTP 客户端** | httpx | 0.27+ | requests, aiohttp | 支持 async + sync 双模式，API 兼容 requests |
| **凭证存储** | keyring | 25.0+ | 手写文件存储 | 跨平台 OS 级凭证安全存储（macOS Keychain / Linux SecretService / Windows Credential Locker） |
| **打包分发** | setuptools + PyPI | — | Poetry, PDM | 标准 Python 打包方式，用户 `pip install skillhub-cli` 一键安装 |

## 3.4 模块划分（模块化单体）

| 模块 | 职责 | 核心技术 |
|------|------|---------|
| skillhub-api | 核心业务逻辑：CRUD、搜索、下载、统计、marketplace 生成 | FastAPI + SQLAlchemy + Pydantic |
| skillhub-cli | 命令行交互：install/publish/search/login/deps/outdated | Click + Rich + httpx + keyring |
| skillhub-web | Web 前端：Marketplace 首页、详情页、登录、依赖图 | React 19 + Ant Design 5 + TanStack Query |
| skillhub-pkg | 共享包格式层：skill.json 校验、tar.gz 打包/解包、双格式转换 | Python tarfile + hashlib + jsonschema |
| skillhub-dep | 依赖解析引擎：DAG 拓扑排序、semver 匹配、循环/冲突检测 | Python graphlib + python-semver |

---

# 四、存储中间件

## 4.1 数据库选型（10 维加权打分矩阵）

### 候选方案

| 方案 | 数据库 | 类型 |
|------|--------|------|
| **A** | PostgreSQL 16 | 关系型 + JSONB + FTS |
| **B** | MySQL 8.4 | 关系型 |
| **C** | PostgreSQL + Elasticsearch | 关系型 + 专用搜索引擎 |

### 打分矩阵

| 维度 | 权重 | PostgreSQL 16 | MySQL 8.4 | PG + ES |
|------|------|--------------|-----------|---------|
| 功能契合度 | 25% | **5** — tsvector+GIN 原生 FTS，JSONB 扩展字段完美 | 3 — FTS 能力弱，无 JSONB | 5 — ES 搜索能力最强 |
| 生态成熟度 | 15% | **5** — 全球第一 RDBMS（DB-Engines 排名） | 5 — 生态同样成熟 | 4 — ES 运维复杂度高 |
| 性能与可扩展性 | 15% | **5** — FTS < 10K 条目性能完全满足 | 4 — InnoDB 索引性能好 | 5 — ES 百万级搜索优势 |
| 运维复杂度 | 10% | **5** — 单组件，Docker 一键启动 | 5 — 同样简单 | 2 — ES 额外组件，JVM 调优 |
| 学习成本 | 10% | **4** — tsvector 需学习但文档充足 | 5 — 最广泛的 SQL 知识 | 3 — ES DSL 学习曲线 |
| 安全与合规 | 10% | **5** — Row Security Policy，细粒度权限 | 4 — 基础权限控制 | 4 — X-Pack 安全 |
| 许可协议 | 5% | **5** — PostgreSQL License (类 MIT) | 5 — GPL (双许可) | 4 — SSPL (ES 8.x+) |
| 国产化替代 | 5% | **5** — 人大金仓/瀚高/openGauss 均兼容 PG | 4 — TDSQL、OceanBase | 4 — 中国信通院搜索引擎 |
| 长期维护 | 3% | **5** — PostgreSQL Global Development Group | 4 — Oracle 主导 | 4 — Elastic 公司 |
| 集成成本 | 2% | **5** — SQLAlchemy 2.0 原生支持 asyncpg | 4 — aiomysql 支持 | 3 — 需额外 ES SDK |
| **加权总分** | — | **4.85** ✅推荐 | **4.10** | **3.87** |

### 决策

**选择 PostgreSQL 16**。理由：
1. tsvector + GIN 索引提供原生全文搜索，Skill 规模 < 10,000 时性能远超需求
2. JSONB 字段存储 `skill_meta`，无需额外 NoSQL 数据库
3. 单组件部署，运维复杂度最低
4. 国产化替代方案丰富（openGauss、人大金仓均 PG 兼容）
5. 当 Skill 数量超过 10,000 或搜索响应超过 500ms 时，可平滑迁移至 PG + ES 方案

## 4.2 缓存选型

| 方案 | 优势 | 劣势 | 适用性 |
|------|------|------|--------|
| **Redis 7** ✅推荐 | Sorted Set 原生排行榜；令牌桶速率限制；pub/sub 缓存失效；集群模式水平扩展 | 内存成本，数据非持久化（需配置 RDB/AOF） | 完美匹配：热门列表、搜索缓存、download_count 排行、presigned URL 缓存、限流计数 |
| Memcached | 纯缓存极致性能 | 无数据结构，无 Sorted Set、无 pub/sub | 仅适合简单 key-value 缓存 |
| 本地缓存 (cachetools) | 零网络延迟 | 多实例不一致，无排行榜 | 仅适合单实例极轻量场景 |

### 决策

**选择 Redis 7-alpine**。关键用途：

| 用途 | Redis 数据结构 | 说明 |
|------|---------------|------|
| 热门 Skill 列表 | String (JSON) | TTL 5min，Skill 发布时主动失效 |
| 搜索结果缓存 | String (JSON) | TTL 5min，按 query hash 缓存 |
| 下载排行榜 | Sorted Set | ZINCRBY 实时更新，ZREVRANGE 获取 Top-N |
| 速率限制 | String (计数器) | sliding window 算法，TTL 自动过期 |
| presigned URL | String | TTL 5min，避免重复生成 MinIO 签名 |
| marketplace.json | String | TTL 10min，任何 Skill 变更时失效 |

---

# 五、文件与对象存储

| 方案 | 优势 | 劣势 | 适用性 |
|------|------|------|--------|
| **MinIO** ✅推荐 | S3 兼容 API；Docker 一键部署；SSE-S3 服务端加密；Web Console 管理界面 | 需要独立存储空间 | 完美匹配：Skill tar.gz 包存储，S3 兼容可无缝迁移云上 |
| 本地文件系统 | 零部署成本 | 无 S3 API 兼容、无加密、不可扩展 | 仅适合极简原型 |
| AWS S3 / 阿里云 OSS | 生产级、无限容量 | 需要云账号和网络 | 生产环境可替代 MinIO |

### 决策

**选择 MinIO RELEASE.2024-11-07**。锁定版本确保可复现。Skill 包通常 < 100KB，MinIO 轻量部署完全满足。生产环境可无缝替换为 AWS S3 或阿里云 OSS。

---

# 六、认证授权

## 6.1 认证方案选型（10 维加权打分矩阵）

### 候选方案

| 方案 | 产品 | 部署模式 |
|------|------|---------|
| **A** | Keycloak 24.0 | 独立容器 |
| **B** | 自建 JWT (PyJWT + bcrypt) | 内嵌 API |
| **C** | Auth0 | SaaS 云服务 |

### 打分矩阵

| 维度 | 权重 | Keycloak 24 | 自建 JWT | Auth0 |
|------|------|------------|---------|-------|
| 功能契合度 | 25% | **5** — OIDC + Device Auth Grant + RBAC + SSO 全覆盖 | 3 — 需自建 Device Auth Grant | 5 — 功能齐全 |
| 生态成熟度 | 15% | **5** — CNCF 项目，22k+ Stars | 3 — 自建无生态 | 5 — 行业领先 SaaS |
| 性能与可扩展性 | 15% | **4** — JVM 基础，内存占用 512MB+ | 5 — 轻量无额外开销 | 4 — 受限于 SaaS 配额 |
| 运维复杂度 | 10% | **3** — Realm 配置 + JVM 调优 | 5 — 无额外运维 | 5 — 零运维 |
| 学习成本 | 10% | **3** — Admin Console + Realm 概念 | 4 — 熟悉 JWT 即可 | 4 — Dashboard 直观 |
| 安全与合规 | 10% | **5** — 企业级安全审计，FIPS 认证 | 2 — 自建安全性难保障 | 5 — SOC 2 认证 |
| 许可协议 | 5% | **5** — Apache 2.0 | 5 — 无许可限制 | 2 — 免费额度有限 |
| 国产化替代 | 5% | **4** — MaxKey (国产 IAM) 可替代 | 4 — 自建不受限 | 1 — SaaS 不满足信创 |
| 长期维护 | 3% | **5** — Red Hat 支持 | 2 — 自行维护 | 5 — Okta 公司 |
| 集成成本 | 2% | **4** — realm-export.json 自动导入 | 5 — 内嵌无集成成本 | 3 — SDK 集成 |
| **加权总分** | — | **4.35** ✅推荐 | **3.52** | **4.02** |

### 决策

**选择 Keycloak 24.0 独立实例**。理由：
1. Device Authorization Grant（CLI 登录）开箱即用，自建需大量开发
2. OIDC + PKCE（Web 登录）标准协议支持
3. RBAC Realm Roles 直接映射 4 级角色
4. 预配置 `realm-export.json` + Docker Compose 自动导入，初始化零配置
5. Phase 3 多租户可通过 Keycloak Organizations 扩展

## 6.2 JWT 验证库

| 方案 | 优势 | 劣势 | 适用性 |
|------|------|------|--------|
| **PyJWT + cryptography** ✅推荐 | 活跃维护，RS256 原生支持，JWKS 解析简洁 | 需手动实现 JWKS 缓存 | 最佳选择：轻量 + 安全 |
| python-jose | 多算法支持 | 维护频率下降，CVE 修复滞后 | 不推荐新项目使用 |
| authlib | 全功能 OAuth2 库 | 重量级，Skill 场景过度 | 适合复杂 OAuth2 Server 场景 |

### 决策

**选择 PyJWT 2.9+ 和 cryptography 43.0+**。API 中间件通过 JWKS 端点获取 Keycloak 公钥，内存缓存 1 小时，JWT 签名验证失败时主动刷新（限频 30 秒）。

---

# 七、安全架构

| 安全层 | 措施 | 选型/方案 | 说明 |
|--------|------|----------|------|
| **传输层** | TLS 终止 | Nginx 1.27 + Let's Encrypt | 生产环境强制 HTTPS，内网 HTTP |
| **应用层** | JWT 认证 | PyJWT RS256 + Keycloak JWKS | 每请求验证 JWT 签名和过期时间 |
| **应用层** | RBAC 鉴权 | Keycloak Realm Roles | 4 级角色权限矩阵 |
| **应用层** | 输入校验 | Pydantic v2 strict mode | 所有 API 入参严格类型校验 |
| **应用层** | SQL 注入防护 | SQLAlchemy ORM | 参数化查询，不使用原生 SQL 拼接 |
| **应用层** | CORS | FastAPI CORSMiddleware | 开发环境 `localhost:*`，生产限定域名 |
| **应用层** | 速率限制 | Redis sliding window | API 100 req/min/user，下载 30 req/min/user |
| **数据层（静态）** | 存储加密 | MinIO SSE-S3 | Skill 包服务端自动加密 |
| **数据层（动态）** | IP 脱敏 | SHA256 hash | download_logs.ip_hash 存储脱敏后 IP |
| **包完整性** | SHA256 校验 | Python hashlib | 上传计算 → PG 存储 → 下载验证 |
| **凭证管理** | OS Keyring | Python keyring 库 | macOS Keychain / Linux SecretService / Windows Credential Locker；fallback `~/.skillhub/credentials.json`（权限 600） |

---

# 八、可观测性与运维

| 组件 | 选型 | 版本 | 用途 |
|------|------|------|------|
| **结构化日志** | structlog | 24.0+ | JSON 格式日志，自动注入 request_id、user_id、时间戳 |
| **请求追踪** | X-Request-ID Header | — | Phase 1 使用 Header 透传；Phase 2 引入 OpenTelemetry |
| **应用指标** | FastAPI /metrics | — | Prometheus 格式，请求计数、延迟直方图、错误率 |
| **健康检查** | FastAPI /health | — | 返回 DB/Redis/MinIO/Keycloak 连通性状态 |
| **API 文档** | Swagger UI + ReDoc | — | FastAPI 自动生成 OpenAPI 3.1 文档 |
| **容器编排** | Docker Compose | 2.x | 一键启动所有服务，健康检查驱动依赖顺序 |
| **反向代理** | Nginx | 1.27-alpine | 生产环境 TLS 终止 + 静态资源服务 + 反向代理 |
| **CI/CD** | GitHub Actions | — | lint + test + build + docker push |

---

# 九、参考开源项目

| 项目 | 地址 | 参考价值 |
|------|------|---------|
| **FastAPI** | github.com/tiangolo/fastapi (78k+ Stars) | 后端框架最佳实践、项目结构参考 |
| **full-stack-fastapi-template** | github.com/tiangolo/full-stack-fastapi-template | FastAPI + SQLAlchemy + React + Docker Compose 全栈模板 |
| **PRPM** | prpm.ai | 竞品参考：CLI 设计、搜索、格式转换 |
| **agent-skills-cli** | github.com (175k+ skills) | 竞品参考：多平台安装器、glob 批量安装 |
| **Agent Skills Hub (skhub)** | skhub.io (3,451+ skills) | 竞品参考：安全评估、Skillset 合集 |
| **PyPI (Warehouse)** | github.com/pypi/warehouse | Python 包管理注册中心参考（搜索、版本管理、下载统计） |
| **Verdaccio** | github.com/verdaccio/verdaccio (16k+ Stars) | 私有 npm 注册中心参考（私有部署、RBAC） |
| **Keycloak** | github.com/keycloak/keycloak (22k+ Stars) | OIDC + RBAC + Device Auth Grant 标准实现 |
| **MinIO** | github.com/minio/minio (48k+ Stars) | S3 兼容对象存储，Docker 部署参考 |
| **python-semver** | github.com/python-semver/python-semver | 语义版本解析库，依赖解析引擎核心 |
| **click** | github.com/pallets/click (15k+ Stars) | CLI 框架最佳实践 |
| **Rich** | github.com/Textualize/rich (50k+ Stars) | 终端美化输出，表格/树/进度条 |

---

# 十、技术栈组合推荐

| 层 | 技术 | 版本 |
|------|------|------|
| **前端框架** | React + TypeScript | 19 + 5.5+ |
| **前端构建** | Vite | 6 |
| **前端 UI** | Ant Design | 5.x |
| **前端状态** | TanStack Query + Zustand | 5.x |
| **前端图表** | @ant-design/charts | latest |
| **后端框架** | FastAPI (async) | 0.115+ |
| **ORM** | SQLAlchemy 2.0 (async) | 2.0+ |
| **数据库迁移** | Alembic | 1.13+ |
| **数据校验** | Pydantic v2 | 2.0+ |
| **HTTP 服务器** | Uvicorn | 0.30+ |
| **CLI 框架** | Click + Rich | 8.1+ / 13.0+ |
| **CLI HTTP** | httpx | 0.27+ |
| **凭证存储** | keyring | 25.0+ |
| **数据库** | PostgreSQL (tsvector + GIN) | 16 |
| **缓存** | Redis | 7 |
| **对象存储** | MinIO (S3 兼容) | RELEASE.2024-11-07 |
| **认证授权** | Keycloak (OIDC + RBAC) | 24.0 |
| **JWT 验证** | PyJWT + cryptography | 2.9+ / 43.0+ |
| **日志** | structlog | 24.0+ |
| **依赖解析** | graphlib (stdlib) + python-semver | 3.0+ |
| **包格式** | tarfile + hashlib (stdlib) + jsonschema | 4.23+ |
| **反向代理** | Nginx | 1.27-alpine |
| **容器编排** | Docker Compose | 2.x |

---

# 十一、技术风险与规避

| # | 风险 | 等级 | 规避策略 |
|:---:|------|:---:|---------|
| R1 | **Cursor/Claude Code 格式规范变更** | 高 | SS-PKG 兼容层抽象隔离，格式转换逻辑集中在 `convert_to_cursor()` / `convert_to_claude()` 两个方法中，变更时只需修改一处 |
| R2 | **PostgreSQL FTS 中文搜索能力有限** | 中 | Phase 1 使用 `simple` 分词器 + `ILIKE` 补充查询；当搜索响应 > 500ms 时引入 `pg_jieba` 或 Elasticsearch |
| R3 | **FastAPI 单人维护风险** | 中 | FastAPI 底层依赖 Starlette（企业级框架），核心逻辑稳定；社区贡献者活跃，即使主维护者离开也有延续性 |
| R4 | **Keycloak JVM 内存占用** | 低 | 限制 `JAVA_OPTS=-Xmx512m`；Phase 1 用户量 < 100，单实例足够 |
| R5 | **MinIO 与 AWS S3 API 兼容差异** | 低 | 使用 MinIO Python SDK（boto3 兼容），迁移到 AWS S3 只需更换 endpoint + credentials |
| R6 | **python-semver 边界 case** | 低 | 依赖声明语法参照 npm semver 规范但范围更小（无 prerelease/metadata），边界清晰 |
| R7 | **CLI 跨平台兼容性** | 低 | 纯 Python 实现，避免系统级依赖；keyring 库跨平台兼容，fallback 文件存储兜底 |

---

# 十二、基础设施部署指南

## 12.1 目录结构

```
skillhub/
├── skillhub-api/              # FastAPI 后端
│   ├── Dockerfile
│   ├── requirements.txt
│   └── skillhub_api/
├── skillhub-cli/              # CLI 工具
│   ├── setup.py
│   └── skillhub_cli/
├── skillhub-web/              # React 前端
│   ├── Dockerfile
│   ├── package.json
│   └── src/
├── skillhub-pkg/              # 共享包格式模块
│   └── skillhub_pkg/
├── docker-compose.yml         # 服务编排
├── .env.example               # 环境变量模板
├── keycloak/
│   └── realm-export.json      # Keycloak Realm 预配置
└── nginx/
    ├── nginx.conf             # Nginx 反向代理配置
    └── certs/                 # TLS 证书（生产环境）
```

## 12.2 快速启动命令

```bash
# 开发环境（不含 Nginx）
docker compose up -d

# 生产环境（含 Nginx TLS）
docker compose --profile production up -d
```

## 12.3 服务端口清单

| 服务 | 容器端口 | 宿主机端口 | 说明 |
|------|---------|-----------|------|
| SkillHub API | 8100 | 8100 | FastAPI 应用 |
| SkillHub Web | 80 | 3000 | React SPA (Nginx 静态) |
| PostgreSQL | 5432 | 25432 | 避免与 AMR PG 冲突 |
| Redis | 6379 | 26379 | 避免与 AMR Redis 冲突 |
| MinIO API | 9000 | 29000 | S3 兼容 API |
| MinIO Console | 9001 | 29001 | Web 管理界面 |
| Keycloak | 8080 | 28080 | 避免与 AMR Keycloak 冲突 |
| Nginx | 80/443 | 80/443 | 生产环境反向代理 |

> 端口规划采用 25xxx~29xxx 段，与 AMR 项目的 5xxx~8xxx 段完全隔离。

## 12.4 服务器操作系统选型

| 环境 | 推荐 OS | 版本 | 说明 |
|------|---------|------|------|
| 开发环境 | macOS / Ubuntu / Windows WSL2 | macOS 14+ / Ubuntu 22.04+ | Docker Desktop 或 OrbStack |
| 生产环境 | Ubuntu Server LTS | 24.04 | 长期支持、Docker 官方支持 |
| 国产化备选 | 统信 UOS / 银河麒麟 | V20 | ARM64/x86_64 双架构 |

## 12.5 硬件资源要求

| 环境 | CPU | 内存 | 磁盘 | 说明 |
|------|:---:|:---:|:---:|------|
| **开发环境** | 2 核 | 4 GB | 20 GB | Docker Desktop 资源分配 |
| **测试环境** | 4 核 | 8 GB | 50 GB | CI 服务器 |
| **生产环境** | 4 核 | 16 GB | 100 GB SSD | 含 Keycloak JVM + PG + MinIO |

**组件级资源参考**：

| 组件 | CPU | 内存 | 磁盘 | 说明 |
|------|:---:|:---:|:---:|------|
| FastAPI API | 0.5 核 | 256 MB | — | Python uvicorn 单 worker |
| React Web (Nginx) | 0.1 核 | 64 MB | — | 静态文件服务 |
| PostgreSQL | 1 核 | 512 MB | 10 GB | Skill 元数据 + FTS 索引 |
| Redis | 0.2 核 | 128 MB | — | 缓存 + 排行榜 |
| MinIO | 0.5 核 | 256 MB | 10 GB | Skill 包存储（包大小 < 100KB） |
| Keycloak | 1 核 | 512 MB | — | JVM 限制 -Xmx512m |
| Nginx | 0.1 核 | 64 MB | — | 反向代理 |
| **合计（开发）** | **~3.4 核** | **~1.8 GB** | **~20 GB** | |

## 12.6 客户端运行环境要求

| 端 | 访问方式 | 最低浏览器要求 | 分辨率 | 网络 |
|----|---------|--------------|--------|------|
| PC Web | Chrome / Edge / Firefox | Chrome 90+ / Edge 90+ / Firefox 90+ | >= 1200px（推荐） | HTTP/HTTPS |
| Tablet Web | Safari / Chrome | Safari 15+ / Chrome 90+ | 768~1199px | HTTP/HTTPS |
| Mobile Web | Safari / Chrome | Safari 15+ / Chrome 90+ | < 768px | HTTP/HTTPS |
| CLI | Terminal | Python 3.11+ + pip | — | HTTPS（API 访问） |

---

# 十三、Phase 1 精简启动方案

## 13.1 精简栈

| 层 | Phase 1 精简选择 | 替代的完整方案 | 说明 |
|----|----------------|-------------|------|
| 搜索引擎 | PG tsvector + GIN | Elasticsearch | Skill < 10,000 时 PG FTS 足够 |
| 消息中间件 | 不引入 | RabbitMQ / Kafka | Phase 1 无异步事件需求 |
| 工作流引擎 | 不引入 | Flowable | Phase 3 审批工作流时引入 |
| 服务治理 | 不引入 | Nacos / Consul | 模块化单体无需注册发现 |
| 链路追踪 | X-Request-ID Header 透传 | OpenTelemetry + Jaeger | Phase 2 引入 |
| CI/CD | GitHub Actions 基础 | ArgoCD + Kubernetes | Phase 1 Docker Compose 部署 |
| 监控告警 | Docker logs + /health | Prometheus + Grafana | Phase 2 引入 |
| 反向代理 | 开发环境不启用 | Nginx | 生产环境通过 `--profile production` 启用 |

## 13.2 Phase 1 最小 Docker Compose

Phase 1 开发环境最小启动服务（6 个容器）：

```
skillhub-postgres      PostgreSQL 16     → 元数据 + 全文搜索
skillhub-redis         Redis 7           → 缓存 + 排行榜 + 限流
skillhub-minio         MinIO             → Skill 包存储
skillhub-keycloak      Keycloak 24       → 认证 + RBAC
skillhub-api           FastAPI           → 后端 API
skillhub-web           React + Nginx     → Web 前端
```

---

# 十四、总结

## 能力-技术-需求映射

| 能力维度 | 核心技术 | PRD 对应需求 |
|---------|---------|-------------|
| **Skill 注册与版本管理** | FastAPI + SQLAlchemy + PostgreSQL + MinIO | US-101, US-102, US-103 |
| **全文搜索与发现** | PostgreSQL tsvector + GIN + Redis 缓存 | US-201, US-202, US-203 |
| **CLI 一键安装/发布** | Click + Rich + httpx + tar.gz + SHA256 | US-301~307 |
| **双平台兼容分发** | skillhub-pkg 兼容层 + marketplace.json | US-301, US-302, US-303, US-501, US-502 |
| **依赖管理引擎** | graphlib (DAG) + python-semver | US-351~355 |
| **企业级认证授权** | Keycloak 24 OIDC + PyJWT + RBAC | US-601, US-602, US-603 |
| **下载统计与趋势** | download_logs 表 + Redis Sorted Set + @ant-design/charts | US-701, US-702 |
| **Web Marketplace** | React 19 + Ant Design 5 + TanStack Query | US-202, US-203, US-353, US-602, US-702 |

## 下一步行动

1. **创建项目仓库**：初始化 `skillhub-api`、`skillhub-cli`、`skillhub-web` 三个子项目
2. **编写 Docker Compose**：配置 6 个基础设施服务，含健康检查和端口映射
3. **配置 Keycloak Realm**：创建 `realm-export.json`，包含 3 个 Client + 4 个 Realm Role
4. **数据库迁移**：使用 Alembic 创建初始迁移（skills/versions/users/tags/dependencies/download_logs）
5. **API 骨架**：搭建 FastAPI 项目结构（路由/服务/仓库/中间件四层）
6. **CLI 骨架**：搭建 Click 项目结构，实现 `login` + `search` 两个最小命令
7. **前端骨架**：搭建 Vite + React + Ant Design 项目，实现 Marketplace 首页框架
8. **端到端验证**：CLI login → publish → search → install 完整链路跑通
