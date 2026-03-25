# SkillHub — 系统架构设计

## System Architecture Design

**企业级 AI Skill 社区平台 | FastAPI + React + PostgreSQL**

| 文档版本 | 状态 | 创建日期 | 密级 |
|---------|------|---------|------|
| V2.2 | 评审修复 | 2026-03-22 | 内部 |

| 版本 | 日期 | 修订人 | 修订内容 |
|------|------|--------|---------|
| V1.0 | 2026-03-22 | 架构组 | 初稿：子系统划分、分层架构、交互设计、数据架构、部署架构、ADR |
| V1.1 | 2026-03-22 | 架构组 | 评审修复：(M1)发布事务边界+补偿策略 (M2)tags纳入search_vector (M3)MinIO版本锁定 (S1)Nginx服务定义 (S2)统一错误体系 (S3).installed.json schema (S4)JWKS缓存策略 (S5)依赖版本锁定 |
| V2.0 | 2026-03-22 | 架构组 | PRD 同步更新：SS-STORE→SS-INFRA 重命名、认证/JWT 技术栈收敛、新增 US-307 outdated、structlog 可观测性、健康检查增加 Keycloak、ADR-08 依赖解析器选型、凭证 fallback 路径统一 |
| V2.1 | 2026-03-22 | 架构组 | 评审修复：M1 API 版本演进策略补全、S1 CORS 配置细化、S2 Docker Compose volumes 顶层声明、S3 ADR-07 状态→已决定 |
| V2.2 | 2026-03-22 | 架构组 | PRD 对齐修复：VIEWER 下载权限回收为仅浏览公开元数据、Claude Code 安装路径细化为 `.claude-plugin/skills/<name>/SKILL.md`、附录残留 `Store` 标签统一 |

**关联文档**：

- 产品需求：`docs/PRD_SkillHub_v1.0.md`
- 追溯矩阵：`docs/se/Master_RTM.json`

---

## 目录

- 一、架构设计总则
  - 1.1 架构设计原则
  - 1.2 架构约束
  - 1.3 非功能需求与架构设计响应
- 二、子系统划分
  - 2.1 划分原则
  - 2.2 子系统总览
  - 2.3 子系统详细定义
- 三、系统分层架构
  - 3.1 后端分层
  - 3.2 前端分层
  - 3.3 CLI 分层
- 四、子系统间交互设计
  - 4.1 核心交互流程
  - 4.2 接口协议总览
- 五、数据架构
  - 5.1 ER 模型
  - 5.2 全文搜索设计
  - 5.3 缓存策略
  - 5.4 对象存储设计
- 六、安全架构
  - 6.1 认证流程
  - 6.2 RBAC 权限矩阵
  - 6.3 安全措施
- 七、部署架构
  - 7.1 Docker Compose 部署拓扑
  - 7.2 端口规划
  - 7.3 可观测性
- 八、技术组件与子系统映射
- 九、架构决策记录（ADR）

---

# 一、架构设计总则

## 1.1 架构设计原则

| 原则 | 说明 | 来源 |
|------|------|------|
| **CLI 优先** | 开发者的主要交互界面是终端，Web 是补充展示；API 设计以 CLI 使用场景为核心驱动 | PRD §9.1 |
| **零配置上手** | `pip install skillhub-cli && skillhub search "review"` 即可使用，无需复杂配置 | PRD §9.1 |
| **双平台兼容** | 所有安装、发布操作同时支持 Cursor 和 Claude Code 格式，通过兼容层抽象隔离 | PRD §3.2 OBJ-3 |
| **依赖可解析** | Skill 之间的依赖关系机器可读、可解析、可校验，DAG 拓扑排序确保安装顺序 | PRD §5.4 |
| **包完整性可验证** | 每个 Skill 包的 SHA256 校验和在上传时计算、下载时验证，确保传输完整性 | PRD §8.5 |
| **渐进式演进** | Phase 1 单体部署，预留微服务拆分边界（Service 层接口隔离），按需演进 | PRD §7.1 |
| **企业级治理** | Keycloak OIDC 认证 + RBAC 四级权限，为后续审批工作流和多租户预留扩展点 | PRD §3.2 OBJ-5 |

## 1.2 架构约束

| 约束项 | 要求 | 来源 |
|--------|------|------|
| 后端语言 | Python 3.11+ | PRD §8.2 |
| 后端框架 | FastAPI 0.115+ (async) | PRD §8.2 |
| ORM | SQLAlchemy 2.0 (async) + Alembic | PRD §8.2 |
| 数据库 | PostgreSQL 16 | PRD §8.2 |
| 缓存 | Redis 7 | PRD §8.2 |
| 对象存储 | MinIO (S3 兼容) | PRD §8.2 |
| 认证 | Keycloak 24.0 (OIDC) | PRD §8.2 |
| CLI 框架 | Click + Rich (Python) | PRD §8.2 |
| 前端框架 | React 19 + TypeScript + Vite 6 | PRD §8.2 |
| UI 组件库 | Ant Design 5 | PRD §8.2 |
| 打包格式 | tar.gz + SHA256 校验和 | PRD §8.2 |
| API 版本化 | URL 路径版本化 `/api/v1/**` | PRD §14.3 |

## 1.3 非功能需求与架构设计响应

| NFR ID | 需求描述 | 目标 | 架构设计响应 | 响应位置 |
|--------|---------|------|-------------|---------|
| NFR-01 | API 响应时间 | P95 < 500ms | FastAPI async + Redis L1 缓存 + PG 索引优化 | §3.1, §5.3 |
| NFR-02 | 全文搜索响应时间 | < 200ms | PostgreSQL tsvector + GIN 索引 + Redis 结果缓存 | §5.2 |
| NFR-03 | Skill 包下载速度 | < 2s (10KB 包) | MinIO 直连 + Redis 缓存 presigned URL | §5.4 |
| NFR-04 | CLI install 端到端耗时 | < 5s | 并行下载依赖 + 本地缓存校验 | §2.3.2 |
| NFR-05 | 系统可用性 | >= 99.5% / 月 | Docker 健康检查 + 自动重启 + PG WAL 归档 | §7.1 |
| NFR-06 | Skill 包完整性 | SHA256 全链路校验 | 上传计算 → 数据库存储 → 下载验证 | §5.4, §6.3 |
| NFR-07 | API 速率限制 | 100 req/min/user | Redis 令牌桶（sliding window） | §6.3 |
| NFR-08 | 下载速率限制 | 30 req/min/user | Redis 令牌桶（独立限流器） | §6.3 |
| NFR-09 | 凭证安全存储 | OS keyring 优先 | macOS Keychain / Linux SecretService / Windows Credential Locker；keyring 不可用时 fallback 到 `~/.skillhub/credentials.json`（文件权限 600） | §6.1 |
| NFR-10 | 全链路 HTTPS | 生产环境强制 | Nginx TLS 终止 + 内网 HTTP | §7.1 |
| NFR-11 | 响应式 Web | Desktop/Tablet/Mobile 三级适配 | Ant Design Grid + 媒体查询断点 | §3.2 |
| NFR-12 | marketplace.json 响应 | < 500ms | Redis 缓存 + Skill 变更时失效 | §5.3 |

---

# 二、子系统划分

## 2.1 划分原则

1. **功能域自治**：每个子系统对应一个内聚的功能域，拥有明确的职责边界
2. **PRD 功能模块对齐**：子系统与 PRD 的四大核心能力（注册/安装/依赖/兼容）对齐
3. **技术栈边界**：后端 API (Python) / CLI (Python) / 前端 (TypeScript) 各自独立
4. **可独立开发**：每个子系统可由不同开发者并行开发，接口契约明确

## 2.2 子系统总览

系统共划分为 **3 大类 7 个子系统**：

```
SkillHub 企业级 AI Skill 社区平台
├── 服务端子系统（4个）—— 核心业务逻辑与基础能力
│   ├── [SS-API]   后端 API 服务 (skillhub-api)
│   ├── [SS-DEP]   依赖解析引擎 (skillhub-dep-resolver)
│   ├── [SS-AUTH]  认证与授权 (skillhub-auth)
│   └── [SS-INFRA] 基础设施层 (skillhub-infra)
│
├── 客户端子系统（2个）—— 面向终端用户
│   ├── [SS-CLI]   CLI 工具 (skillhub-cli)
│   └── [SS-WEB]   Web 前端 (skillhub-web)
│
└── 公共模块（1个）—— 跨子系统共享
    └── [SS-PKG]   包格式与兼容层 (skillhub-pkg)
```

## 2.3 子系统详细定义

### 2.3.1 SS-API — 后端 API 服务

| 属性 | 说明 |
|------|------|
| **职责** | 核心业务逻辑承载：Skill CRUD、版本管理、搜索、下载统计、marketplace.json 生成 |
| **技术栈** | FastAPI 0.115+ / SQLAlchemy 2.0 (async) / Pydantic v2 |
| **对外接口** | RESTful API (`/api/v1/*`) |
| **关联 DR** | US-101, US-102, US-201, US-202, US-203, US-304, US-501, US-502, US-701, US-702 |

**模块划分**（Python 包结构）：

```
skillhub_api/
├── main.py                    # FastAPI 应用入口
├── config.py                  # 配置管理（Pydantic Settings）
├── api/                       # 路由层
│   ├── v1/
│   │   ├── skills.py          # Skill CRUD + 搜索 + 下载
│   │   ├── versions.py        # 版本管理
│   │   ├── dependencies.py    # 依赖查询（树/平铺/反向）
│   │   ├── marketplace.py     # marketplace.json 生成
│   │   ├── auth.py            # 认证端点代理
│   │   └── stats.py           # 统计端点
│   └── deps.py                # FastAPI 依赖注入
├── services/                  # 业务逻辑层
│   ├── skill_service.py       # Skill 领域逻辑
│   ├── version_service.py     # 版本管理逻辑
│   ├── search_service.py      # 搜索逻辑
│   ├── package_service.py     # 包上传/下载协调
│   ├── stats_service.py       # 统计聚合
│   └── marketplace_service.py # marketplace.json 聚合
├── models/                    # SQLAlchemy ORM 模型
│   ├── skill.py
│   ├── skill_version.py
│   ├── skill_dependency.py
│   ├── download_log.py
│   └── user.py
├── schemas/                   # Pydantic 请求/响应 Schema
│   ├── skill.py
│   ├── version.py
│   ├── dependency.py
│   └── marketplace.py
├── repositories/              # 数据访问层
│   ├── skill_repo.py
│   ├── version_repo.py
│   └── download_repo.py
└── middleware/                # 中间件
    ├── auth.py                # JWT 验证中间件
    ├── rate_limit.py          # 速率限制
    └── error_handler.py       # 统一异常处理
```

### 2.3.2 SS-CLI — CLI 工具

| 属性 | 说明 |
|------|------|
| **职责** | 命令行交互入口：install/publish/search/list/info/login/deps/update/uninstall/check/init/outdated |
| **技术栈** | Click + Rich + httpx (async HTTP) + keyring |
| **分发方式** | PyPI 发布 (`pip install skillhub-cli`) |
| **关联 DR** | US-101~103, US-201, US-203, US-301~307, US-351~355, US-601 |

**模块划分**：

```
skillhub_cli/
├── __main__.py                # 入口
├── cli.py                     # Click 命令组定义
├── commands/                  # 子命令实现
│   ├── install.py             # install（含级联依赖安装）
│   ├── publish.py             # publish（含依赖校验）
│   ├── search.py              # search
│   ├── info.py                # info
│   ├── list_cmd.py            # list
│   ├── update.py              # update
│   ├── uninstall.py           # uninstall（依赖感知）
│   ├── deps.py                # deps（依赖树查看）
│   ├── check.py               # check（一致性扫描）
│   ├── login.py               # login（Device Auth Grant）
│   ├── outdated.py            # outdated（过期检测，比对本地与远程版本）
│   └── init_cmd.py            # init（骨架生成）
├── core/                      # 核心逻辑
│   ├── api_client.py          # HTTP 客户端（httpx）
│   ├── agent_detector.py      # 项目 Agent 格式自动检测
│   ├── installer.py           # 安装执行器（解包 + 放置文件）
│   ├── publisher.py           # 打包 + 上传执行器
│   ├── dep_resolver.py        # 客户端依赖解析（配合 API resolve 端点）
│   └── credential_store.py    # 凭证存储（keyring 优先）
├── formatters/                # 输出格式化
│   ├── table.py               # Rich 表格
│   ├── tree.py                # Rich 依赖树
│   └── progress.py            # Rich 进度条
└── config.py                  # CLI 配置（~/.skillhub/config.json）
```

**本地安装状态文件** `.installed.json`（位于项目根目录）：

```json
{
  "version": 1,
  "skills": {
    "code-review-expert": {
      "version": "1.2.0",
      "installed_at": "2026-03-22T10:30:00Z",
      "agent_type": "cursor",
      "checksum_sha256": "a1b2c3...",
      "source": "skillhub",
      "install_path": ".cursor/skills/code-review-expert/SKILL.md",
      "dependencies": ["prompt-utils@1.0.0"]
    }
  }
}
```

> 此文件由 CLI install/update/uninstall 命令维护，list/check 命令读取。建议加入 `.gitignore`。

**Agent 自动检测逻辑**（`agent_detector.py`）：

```python
def detect_agent_type(project_dir: Path) -> AgentType:
    has_cursor = (project_dir / ".cursor").is_dir()
    has_claude = (
        (project_dir / ".claude").is_dir()
        or (project_dir / "CLAUDE.md").is_file()
    )

    if has_cursor and has_claude:
        return AgentType.BOTH  # 交互式提示用户选择
    elif has_cursor:
        return AgentType.CURSOR
    elif has_claude:
        return AgentType.CLAUDE_CODE
    else:
        return AgentType.CURSOR  # 默认 Cursor 格式
```

### 2.3.3 SS-WEB — Web 前端

| 属性 | 说明 |
|------|------|
| **职责** | Marketplace 浏览界面：首页搜索+分类+卡片、Skill 详情页、依赖关系可视化、统计面板、OIDC 登录 |
| **技术栈** | React 19 + TypeScript 5.5 + Vite 6 + Ant Design 5 + React Router 7 |
| **状态管理** | Zustand (轻量) + React Query (服务端状态) |
| **关联 DR** | US-202, US-203, US-353, US-602, US-702 |

**页面结构**：

```
skillhub-web/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── pages/
│   │   ├── Home/                  # Marketplace 首页
│   │   │   ├── index.tsx          # 搜索栏 + 统计条 + 卡片网格
│   │   │   ├── SkillCard.tsx      # Skill 卡片组件
│   │   │   └── CategorySidebar.tsx # 分类侧边栏
│   │   ├── SkillDetail/           # Skill 详情页
│   │   │   ├── index.tsx          # 主布局（左 70% + 右 30%）
│   │   │   ├── ReadmeViewer.tsx   # README Markdown 渲染
│   │   │   ├── VersionHistory.tsx # 版本历史 Tab
│   │   │   ├── InstallGuide.tsx   # 安装命令框（一键复制）
│   │   │   ├── DownloadChart.tsx  # 下载趋势迷你图
│   │   │   ├── DependencyGraph.tsx # 依赖关系可视化图
│   │   │   └── MetadataPanel.tsx  # 元数据面板
│   │   └── Login/                 # Keycloak OIDC 登录
│   │       └── Callback.tsx       # OIDC 回调处理
│   ├── components/                # 共享组件
│   │   ├── Layout.tsx             # 全局布局
│   │   ├── SearchBar.tsx          # 全局搜索组件
│   │   └── CompatBadge.tsx        # 兼容性标记（Cursor/Claude Code 图标）
│   ├── services/                  # API 调用层
│   │   ├── api.ts                 # Axios/Fetch 封装
│   │   ├── skillApi.ts            # Skill 相关 API
│   │   └── authApi.ts             # 认证相关 API
│   ├── hooks/                     # 自定义 Hooks
│   │   ├── useSkills.ts           # React Query: Skill 列表/搜索
│   │   ├── useSkillDetail.ts      # React Query: Skill 详情
│   │   └── useAuth.ts             # 认证状态管理
│   ├── stores/                    # Zustand 状态
│   │   └── authStore.ts           # 认证状态
│   └── utils/
│       └── keycloak.ts            # Keycloak OIDC + PKCE 配置
└── vite.config.ts
```

### 2.3.4 SS-PKG — 包格式与兼容层

| 属性 | 说明 |
|------|------|
| **职责** | skill.json 规范定义与校验、tar.gz 打包/解包、Cursor/Claude Code 双格式转换、SHA256 校验 |
| **技术栈** | Python tarfile + hashlib + jsonschema |
| **使用方式** | 作为 Python 包被 SS-API 和 SS-CLI 引用 |
| **关联 DR** | US-103, US-301, US-302, US-303 |

**核心接口**：

```python
class PackageService:
    def pack(self, skill_dir: Path) -> tuple[bytes, str]:
        """打包 Skill 目录为 tar.gz，返回 (包内容, sha256)"""

    def unpack(self, data: bytes, target_dir: Path, agent: AgentType) -> None:
        """解包并按 Agent 类型放置文件"""

    def validate_skill_json(self, skill_json: dict) -> ValidationResult:
        """校验 skill.json 格式和必填字段"""

    def convert_to_cursor(self, skill_data: dict, target: Path) -> None:
        """生成 Cursor 格式：.cursor/skills/<name>/SKILL.md"""

    def convert_to_claude(self, skill_data: dict, target: Path) -> None:
        """生成 Claude Code 格式：.claude-plugin/plugin.json + .claude-plugin/skills/<name>/SKILL.md"""

    def compute_checksum(self, data: bytes) -> str:
        """计算 SHA256 校验和"""
```

### 2.3.5 SS-DEP — 依赖解析引擎

| 属性 | 说明 |
|------|------|
| **职责** | DAG 拓扑排序、semver 版本匹配、循环依赖检测、冲突检测、依赖树/反向依赖查询 |
| **技术栈** | Python graphlib (DAG) + python-semver |
| **使用方式** | 作为 Python 包被 SS-API 引用，通过 API 暴露给 SS-CLI |
| **关联 DR** | US-351, US-352, US-353, US-354, US-355 |

**核心接口**：

```python
class DependencyResolver:
    def resolve(
        self, skill_name: str, version: str, *, include_optional: bool = False
    ) -> InstallPlan:
        """解析依赖树，返回拓扑排序后的安装计划
        - 递归解析 dependencies 和 optionalDependencies
        - 检测循环依赖（A→B→A）
        - 版本冲突检测（A 要求 X>=2.0，B 要求 X<2.0）
        - 已安装版本满足时自动跳过
        """

    def build_tree(self, skill_name: str, version: str) -> DependencyTree:
        """构建依赖树（用于 CLI deps 和 Web 可视化）"""

    def find_dependents(self, skill_name: str) -> list[DependentInfo]:
        """反向查找：谁依赖了此 Skill"""

    def check_consistency(self, installed: list[InstalledSkill]) -> list[Conflict]:
        """检查已安装 Skill 的依赖一致性"""

@dataclass
class InstallPlan:
    steps: list[InstallStep]      # 拓扑排序后的安装步骤
    total_size: int               # 总下载大小
    conflicts: list[Conflict]     # 版本冲突列表（空=无冲突）
    optional: list[InstallStep]   # 可选依赖列表

@dataclass
class InstallStep:
    name: str
    version: str
    is_already_installed: bool
    needs_upgrade: bool
```

**版本匹配算法**：

```
semver 表达式解析优先级：
1. 精确版本 "1.2.0"          → ==1.2.0
2. 最新版本 "latest"         → 取注册中心最新发布版
3. 兼容范围 "^1.2.0"         → >=1.2.0 <2.0.0
4. 补丁范围 "~1.2.0"         → >=1.2.0 <1.3.0
5. 最小版本 ">=1.0.0"        → >=1.0.0
6. 复合范围 ">=1.0.0 <3.0.0" → >=1.0.0 AND <3.0.0

冲突解析策略：
- 取所有约束的交集
- 交集为空 → 报告冲突 + 输出冲突路径
- 交集非空 → 取交集内最新版本
```

**循环依赖检测**：

```
使用 graphlib.TopologicalSorter：
1. 构建有向图：每条 dependency 声明 → 一条有向边
2. 调用 static_order() → 成功 = 无环 → 返回拓扑序
3. 抛出 CycleError → 提取环路径 → 返回循环依赖详情
```

### 2.3.6 SS-AUTH — 认证与授权

| 属性 | 说明 |
|------|------|
| **职责** | Keycloak OIDC JWT 验证、Device Auth Grant (CLI)、PKCE (Web)、四级 RBAC 权限控制 |
| **技术栈** | Keycloak 24.0 + PyJWT + cryptography |
| **部署方式** | Keycloak 独立容器 + Python 认证中间件嵌入 SS-API |
| **关联 DR** | US-601, US-602, US-603 |

**Keycloak Realm 配置**：

```
Realm: skillhub
├── Clients:
│   ├── skillhub-web          # Web 前端 (public, PKCE)
│   │   ├── Access Type: public
│   │   ├── Standard Flow: enabled
│   │   ├── PKCE: S256
│   │   └── Redirect URIs: http://localhost:3000/*
│   ├── skillhub-cli          # CLI 工具 (public, Device Auth)
│   │   ├── Access Type: public
│   │   ├── Device Authorization Grant: enabled
│   │   └── Token Lifespan: access=15min, refresh=30days
│   └── skillhub-api          # 后端 (confidential, Service Account)
│       ├── Access Type: confidential
│       └── Service Account: enabled
├── Realm Roles:
│   ├── ADMIN                 # 全部权限
│   ├── TEAM_LEAD             # 发布管理 + 团队统计
│   ├── DEVELOPER             # 发布 + 下载 + 搜索
│   └── VIEWER                # 搜索浏览公开 Skill 元数据（不含下载）
└── Default Role: VIEWER
```

**JWT Claims 结构**：

```json
{
  "sub": "keycloak-user-id",
  "preferred_username": "zhangsan",
  "email": "zhangsan@example.com",
  "realm_access": {
    "roles": ["DEVELOPER"]
  },
  "resource_access": {
    "skillhub-api": {
      "roles": ["skill:publish", "skill:download"]
    }
  }
}
```

### 2.3.7 SS-INFRA — 基础设施层

| 属性 | 说明 |
|------|------|
| **职责** | 元数据持久化(PG)、全文搜索(tsvector+GIN)、Skill 包存储(MinIO/S3)、缓存与排行榜(Redis)、认证(Keycloak) |
| **技术栈** | PostgreSQL 16 + MinIO RELEASE.2024-11-07 + Redis 7 + Keycloak 24 |
| **使用方式** | 被 SS-API 通过 Repository 层访问 |
| **关联 DR** | US-101, US-102, US-201, US-351, US-501, US-701 |

**存储职责划分**：

| 存储 | 职责 | 数据类型 |
|------|------|---------|
| **PostgreSQL** | 结构化元数据 + 全文搜索 | skills, versions, dependencies, users, download_logs |
| **MinIO** | 二进制包存储 | Skill tar.gz 包，按 `skills/{name}/{version}/{name}-{version}.tar.gz` 路径组织 |
| **Redis** | 缓存 + 排行榜 + 速率限制 | 热门 Skill 列表、搜索结果缓存、download_count 排行榜(Sorted Set)、API 限流计数器 |

---

# 三、系统分层架构

## 3.1 后端分层（SS-API）

```
┌─────────────────────────────────────────────────────┐
│                   API 路由层 (api/)                   │
│  FastAPI Router: 请求解析 → 参数校验 → 路由分发       │
│  Pydantic Schema: 请求/响应序列化                     │
├─────────────────────────────────────────────────────┤
│               中间件层 (middleware/)                   │
│  JWT 认证 → RBAC 鉴权 → 速率限制 → 异常处理          │
├─────────────────────────────────────────────────────┤
│               业务逻辑层 (services/)                   │
│  SkillService → VersionService → SearchService       │
│  PackageService → StatsService → MarketplaceService  │
│  DependencyResolver (SS-DEP)                         │
├─────────────────────────────────────────────────────┤
│               数据访问层 (repositories/)               │
│  SQLAlchemy async session → CRUD 封装                │
│  MinIO S3 client → 包上传/下载                        │
│  Redis async client → 缓存/排行榜                     │
├─────────────────────────────────────────────────────┤
│              基础设施层 (models/ + config)              │
│  SQLAlchemy ORM Models + Alembic Migrations          │
│  Pydantic Settings (env-based config)                │
└─────────────────────────────────────────────────────┘
```

**层间调用规则**：
- 路由层 → 只调用 Service 层，不直接访问 Repository
- Service 层 → 调用 Repository 层，可跨 Service 调用
- Repository 层 → 只操作数据存储，不含业务逻辑
- 中间件层 → 横切关注点，对所有路由生效

**统一错误响应格式**：

所有 API 错误响应统一为以下 JSON 结构：

```json
{
  "error_code": "SKILL_NOT_FOUND",
  "message": "Skill 'non-existent-skill' not found",
  "detail": {
    "skill_name": "non-existent-skill"
  },
  "request_id": "req_abc123"
}
```

| HTTP 状态码 | error_code 示例 | 说明 |
|:---:|------|------|
| 400 | `INVALID_SKILL_JSON`, `INVALID_VERSION` | 请求参数校验失败 |
| 401 | `TOKEN_EXPIRED`, `TOKEN_INVALID` | 认证失败 |
| 403 | `PERMISSION_DENIED` | 权限不足 |
| 404 | `SKILL_NOT_FOUND`, `VERSION_NOT_FOUND` | 资源不存在 |
| 409 | `VERSION_EXISTS`, `SKILL_NAME_TAKEN` | 资源冲突 |
| 422 | `CIRCULAR_DEPENDENCY`, `DEPENDENCY_CONFLICT` | 依赖解析错误 |
| 429 | `RATE_LIMIT_EXCEEDED` | 速率限制 |
| 500 | `INTERNAL_ERROR` | 服务端异常 |

> 实现位置：`middleware/error_handler.py` 统一捕获异常并转换为上述格式。

**API 版本演进策略**：

Phase 1 所有端点使用 `/api/v1/` URL 路径版本。后续版本迁移遵循以下规则：

| 规则 | 说明 |
|------|------|
| **并行运行** | v1 和 v2 端点在同一进程中并行运行（FastAPI 多 Router 挂载） |
| **Deprecated 标记** | v1 端点返回 `Deprecation: true` + `Sunset: <date>` HTTP Header |
| **过渡期** | v1 保持至少 6 个月可用，过渡期内输出废弃日志（structlog warning） |
| **CLI 协商** | CLI 可通过 `Accept: application/vnd.skillhub.v1+json` Header 指定版本（可选） |
| **迁移指南** | v2 发布时同步提供迁移文档，列出所有 breaking changes 和迁移步骤 |

## 3.2 前端分层（SS-WEB）

```
┌─────────────────────────────────────────────────────┐
│                   页面层 (pages/)                      │
│  Home / SkillDetail / Login                          │
│  页面级组件编排 + 布局定义                              │
├─────────────────────────────────────────────────────┤
│               组件层 (components/)                     │
│  SkillCard / SearchBar / DependencyGraph /            │
│  CompatBadge / InstallGuide                          │
├─────────────────────────────────────────────────────┤
│             状态管理层 (hooks/ + stores/)               │
│  React Query: 服务端状态（Skill 列表/详情/搜索）       │
│  Zustand: 客户端状态（认证/UI 偏好）                   │
├─────────────────────────────────────────────────────┤
│              API 服务层 (services/)                    │
│  Axios/Fetch 封装 + JWT 自动注入 + 错误统一处理       │
└─────────────────────────────────────────────────────┘
```

## 3.3 CLI 分层（SS-CLI）

```
┌─────────────────────────────────────────────────────┐
│                命令层 (commands/)                      │
│  Click 命令定义 + 参数解析 + 用户交互                  │
├─────────────────────────────────────────────────────┤
│              格式化层 (formatters/)                    │
│  Rich 表格/树/进度条 + 彩色输出                       │
├─────────────────────────────────────────────────────┤
│               核心逻辑层 (core/)                       │
│  APIClient / AgentDetector / Installer /              │
│  Publisher / DepResolver / CredentialStore            │
├─────────────────────────────────────────────────────┤
│              包格式层 (SS-PKG)                         │
│  PackageService + skill.json 校验                     │
└─────────────────────────────────────────────────────┘
```

---

# 四、子系统间交互设计

## 4.1 核心交互流程

### 4.1.1 Skill 发布流程

```
CLI (publish)                       API                        MinIO        PG
    │                                │                           │           │
    ├─ 1. 校验 skill.json 格式 ──────┤                           │           │
    ├─ 2. 打包 tar.gz + SHA256 ──────┤                           │           │
    ├─ 3. POST /api/v1/skills ───────►                           │           │
    │      (multipart: metadata      │                           │           │
    │       + package file)          │                           │           │
    │                                ├─ 4. 校验依赖声明存在 ──────┤           │
    │                                ├─ 5. 循环依赖检测 ──────────┤           │
    │                                │                           │           │
    │                         ┌──────┤  ═══ BEGIN TX ═══         │           │
    │                         │      ├─ 6. 写入元数据 ────────────┼───────────►
    │                         │      ├─ 7. 写入 skill_dependencies ──────────►
    │                         │      ├─ 8. 更新 search_vector ───┼───────────►
    │                         │      ├─ 9. 存储包到 MinIO ────────►           │
    │                         │      │     (失败 → ROLLBACK TX)   │           │
    │                         └──────┤  ═══ COMMIT TX ═══        │           │
    │                                │                           │           │
    │                          ◄─────┤ 10. 返回 skill URL + 版本  │           │
    ◄──── 11. 显示发布成功 ──────────┤                           │           │
```

**事务与补偿策略**：

| 步骤 | 失败场景 | 处理方式 |
|------|---------|---------|
| 6~8 PG 写入 | 数据库异常 | SQLAlchemy 自动 ROLLBACK 事务，无残留数据 |
| 9 MinIO 上传 | 网络/存储异常 | ROLLBACK 数据库事务，返回 500 错误 |
| 9 MinIO 成功但 COMMIT 失败 | 极端场景 | 补偿：定时任务扫描 MinIO 中无 PG 记录的孤儿包并清理（每小时执行） |

> **设计决策**：先写 PG 后写 MinIO。PG 事务可原子回滚，MinIO 无事务支持。先 PG 后 MinIO 的好处是：PG 失败时无需清理 MinIO；MinIO 失败时直接回滚 PG 即可。仅 COMMIT 失败时需要补偿清理。

### 4.1.2 Skill 安装流程（含依赖级联）

```
CLI (install)                       API                        MinIO     本地文件系统
    │                                │                           │           │
    ├─ 1. 检测项目 Agent 类型 ───────┤                           │           │
    ├─ 2. POST /api/v1/skills/resolve ►                          │           │
    │      {name, version,           │                           │           │
    │       include_optional}        │                           │           │
    │                                ├─ 3. 递归解析依赖 ──────────┤           │
    │                                ├─ 4. 拓扑排序 ─────────────┤           │
    │                                ├─ 5. 冲突检测 ─────────────┤           │
    │                          ◄─────┤ 6. 返回 InstallPlan       │           │
    │                                │    (steps + conflicts)    │           │
    ├─ 7. 展示依赖树 + 确认 ─────────┤                           │           │
    │                                │                           │           │
    │  ── 对每个 InstallStep 循环 ── │                           │           │
    ├─ 8. GET /skills/{n}/versions   │                           │           │
    │      /{v}/download ────────────►                           │           │
    │                                ├─ 9. 生成 presigned URL ───►           │
    │                          ◄─────┤ 10. Redirect/URL          │           │
    ├─ 11. 下载 tar.gz ──────────────┼───────────────────────────►           │
    ├─ 12. 校验 SHA256 ──────────────┤                           │           │
    ├─ 13. 解包 + 格式转换 ──────────┤                           │           │
    ├─ 14. 放置到目标目录 ───────────┼───────────────────────────┼───────────►
    │      (.cursor/skills/ 或       │                           │           │
    │       .claude-plugin/)         │                           │           │
    ├─ 15. 更新 .installed.json ─────┤                           │           │
    │  ── 循环结束 ──────────────────┤                           │           │
    │                                │                           │           │
    ├─ 16. POST /download event ─────►                           │           │
    │                                ├─ 17. 记录 download_log ───┤           │
    ◄──── 18. 显示安装完成 ──────────┤                           │           │
```

### 4.1.3 搜索流程

```
CLI/Web (search)                    API                        PG         Redis
    │                                │                          │            │
    ├─ GET /api/v1/skills?q=...  ────►                          │            │
    │                                ├─ 1. 检查 Redis 缓存 ─────┼────────────►
    │                                │    (cache key = q+filters)│            │
    │                                │    HIT → 返回缓存结果     │      ◄─────┤
    │                                │    MISS ↓                 │            │
    │                                ├─ 2. PostgreSQL FTS ───────►            │
    │                                │    to_tsquery(q) →        │            │
    │                                │    search_vector @@ query │            │
    │                          ◄─────┤ 3. 返回排序结果           │            │
    │                                ├─ 4. 写入 Redis 缓存 ──────┼────────────►
    │                                │    TTL = 5min             │            │
```

### 4.1.4 CLI 登录流程（Device Authorization Grant）

```
CLI (login)                    Keycloak                     浏览器
    │                             │                           │
    ├─ 1. POST /realms/skillhub   │                           │
    │      /protocol/openid-      │                           │
    │      connect/auth/device ───►                           │
    │                        ◄────┤ 2. 返回 device_code       │
    │                             │    + user_code + URI      │
    ├─ 3. 终端显示：              │                           │
    │    "访问 {URI}"             │                           │
    │    "输入代码: {user_code}"  │                           │
    │                             │                     ◄─────┤ 4. 用户浏览器
    │                             │                           │    访问 URI
    │                             ◄───────────────────────────┤ 5. 输入 user_code
    │                             ◄───────────────────────────┤ 6. Keycloak 登录
    │                             ├───────────────────────────► 7. 授权成功
    │                             │                           │
    ├─ 8. 轮询 POST /token ──────►                           │
    │      grant_type=            │                           │
    │      device_code            │                           │
    │                        ◄────┤ 9. 返回 access_token      │
    │                             │    + refresh_token        │
    ├─ 10. 存储到 keyring ────────┤                           │
    ◄──── 11. 显示登录成功 ───────┤                           │
```

## 4.2 接口协议总览

| 交互 | 协议 | 数据格式 |
|------|------|---------|
| CLI → API | HTTPS REST | JSON + multipart/form-data (上传) |
| Web → API | HTTPS REST | JSON |
| API → PostgreSQL | TCP | SQL (SQLAlchemy ORM) |
| API → MinIO | HTTPS S3 | Binary (tar.gz) |
| API → Redis | TCP | Redis Protocol |
| CLI → Keycloak | HTTPS | OAuth 2.0 Device Auth Grant |
| Web → Keycloak | HTTPS | OIDC Authorization Code + PKCE |
| Claude Code → API | HTTPS | marketplace.json (Anthropic schema) |

---

# 五、数据架构

## 5.1 ER 模型

```
┌─────────────────────────┐
│         users           │
├─────────────────────────┤
│ id          UUID PK     │
│ keycloak_sub VARCHAR UK │
│ username    VARCHAR UK  │
│ display_name VARCHAR    │
│ email       VARCHAR     │
│ role        VARCHAR     │ ── ADMIN/TEAM_LEAD/DEVELOPER/VIEWER
│ avatar_url  VARCHAR     │
│ created_at  TIMESTAMP   │
│ updated_at  TIMESTAMP   │
└───────┬─────────────────┘
        │ 1
        │
        │ N
┌───────▼─────────────────┐       ┌──────────────────────────┐
│        skills           │       │      skill_tags          │
├─────────────────────────┤       ├──────────────────────────┤
│ id          UUID PK     │──1:N──│ id          UUID PK      │
│ name        VARCHAR UK  │       │ skill_id    UUID FK      │
│ display_name VARCHAR    │       │ tag         VARCHAR      │
│ description TEXT        │       └──────────────────────────┘
│ category    VARCHAR IDX │
│ visibility  VARCHAR     │ ── public / team / private (Phase 3+)
│ author_id   UUID FK     │
│ download_count INTEGER  │
│ avg_rating  DECIMAL     │ ── Phase 2
│ status      VARCHAR     │ ── draft / published / deprecated
│ search_vector TSVECTOR  │ ── GIN 索引
│ created_at  TIMESTAMP   │
│ updated_at  TIMESTAMP   │
└───────┬─────────────────┘
        │ 1
        │
        │ N
┌───────▼─────────────────┐
│    skill_versions       │
├─────────────────────────┤
│ id          UUID PK     │
│ skill_id    UUID FK     │
│ version     VARCHAR     │ ── semver 格式
│ changelog   TEXT        │
│ s3_key      VARCHAR     │ ── MinIO 存储路径
│ checksum_sha256 VARCHAR │
│ file_size   INTEGER     │
│ skill_meta  JSONB       │ ── skill.json 完整内容
│ published_at TIMESTAMP  │
│ created_at  TIMESTAMP   │
│ UK(skill_id, version)   │
└───────┬─────────────────┘
        │ 1
        │
        ├──── N ───────────────────────────────┐
        │                                      │
┌───────▼──────────────────────┐  ┌────────────▼─────────────┐
│    skill_dependencies        │  │    download_logs         │
├──────────────────────────────┤  ├──────────────────────────┤
│ id          UUID PK          │  │ id          UUID PK      │
│ version_id  UUID FK IDX      │  │ skill_id    UUID FK      │
│ dependency_skill_name VARCHAR│  │ version_id  UUID FK      │
│ version_range VARCHAR        │  │ user_id     UUID FK      │ ── 必填，下载需认证（DEVELOPER / TEAM_LEAD / ADMIN）
│ is_optional  BOOLEAN         │  │ agent_type  VARCHAR      │ ── cursor/claude_code/cli/web
│ resolved_version_id UUID FK  │  │ ip_hash     VARCHAR      │ ── SHA256 脱敏
│ IDX(dependency_skill_name)   │  │ downloaded_at TIMESTAMP  │
└──────────────────────────────┘  │ IDX(skill_id, downloaded_at) │
                                  └──────────────────────────┘
```

**唯一约束**：
- `skills.name` — UNIQUE（Skill 名称全局唯一，kebab-case）
- `(skill_versions.skill_id, skill_versions.version)` — UNIQUE（同 Skill 同版本唯一）
- `users.keycloak_sub` — UNIQUE（Keycloak 用户 ID 唯一）

## 5.2 全文搜索设计

**索引策略**：使用 PostgreSQL 原生 tsvector + GIN 索引，避免引入外部搜索引擎。

**search_vector 生成**（使用触发器自动维护）：

```sql
CREATE OR REPLACE FUNCTION update_skill_search_vector()
RETURNS TRIGGER AS $$
DECLARE
    tag_text TEXT;
BEGIN
    -- 聚合该 Skill 的所有 tags 为空格分隔文本
    SELECT string_agg(t.tag, ' ') INTO tag_text
    FROM skill_tags t
    WHERE t.skill_id = NEW.id;

    NEW.search_vector :=
        setweight(to_tsvector('simple', coalesce(NEW.name, '')), 'A') ||
        setweight(to_tsvector('simple', coalesce(NEW.display_name, '')), 'A') ||
        setweight(to_tsvector('simple', coalesce(NEW.description, '')), 'B') ||
        setweight(to_tsvector('simple', coalesce(tag_text, '')), 'B');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_skill_search_vector
    BEFORE INSERT OR UPDATE OF name, display_name, description
    ON skills
    FOR EACH ROW
    EXECUTE FUNCTION update_skill_search_vector();

-- tag 变更时同步刷新对应 skill 的 search_vector
CREATE OR REPLACE FUNCTION refresh_skill_search_on_tag_change()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE skills SET updated_at = now()
    WHERE id = coalesce(NEW.skill_id, OLD.skill_id);
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_tag_change_refresh_search
    AFTER INSERT OR UPDATE OR DELETE ON skill_tags
    FOR EACH ROW
    EXECUTE FUNCTION refresh_skill_search_on_tag_change();

CREATE INDEX idx_skills_search ON skills USING GIN (search_vector);
```

**搜索查询**：

```sql
SELECT s.*, ts_rank(s.search_vector, query) AS rank
FROM skills s, plainto_tsquery('simple', :search_term) query
WHERE s.search_vector @@ query
   AND s.status = 'published'
ORDER BY rank DESC, s.download_count DESC
LIMIT :limit OFFSET :offset;
```

**中文搜索补充**：Phase 1 使用 `simple` 分词器（按空格和标点分词），对中文描述额外添加 `ILIKE` 补充查询。后续可引入 `zhparser` 或 `pg_jieba` 扩展。

**Tag 搜索**：(1) tags 已纳入 search_vector（权重 B），全文搜索自动覆盖；(2) 精确 tag 筛选通过 `--tag` 参数使用 `EXISTS` 子查询匹配 `skill_tags` 表。

## 5.3 缓存策略

| 缓存键 | 数据内容 | TTL | 失效策略 |
|--------|---------|-----|---------|
| `skills:hot:list` | 热门 Skill 列表 (下载量前 12) | 5min | Skill 发布/下载时主动失效 |
| `skills:search:{hash}` | 搜索结果 | 5min | Skill 发布/更新时 pattern 失效 |
| `skills:detail:{name}` | Skill 详情 (含最新版本) | 10min | 该 Skill 更新时主动失效 |
| `skills:deps:{name}:{ver}` | 依赖树 | 30min | 依赖 Skill 发布新版时失效 |
| `marketplace:json` | marketplace.json 完整内容 | 10min | 任何 Skill 发布/更新时失效 |
| `downloads:ranking` | 下载量排行榜 (Redis Sorted Set) | 实时 | ZINCRBY 实时更新 |
| `ratelimit:{user}:{endpoint}` | 速率限制计数器 | 1min | 自动过期 |
| `presigned:{key}` | MinIO 预签名 URL | 5min | 自动过期 |

**缓存层级**：单层 Redis 缓存（系统规模不需要多级缓存）。

## 5.4 对象存储设计

**MinIO Bucket 结构**：

```
skillhub-packages/
├── skills/
│   ├── code-review-expert/
│   │   ├── 1.0.0/
│   │   │   └── code-review-expert-1.0.0.tar.gz
│   │   ├── 1.1.0/
│   │   │   └── code-review-expert-1.1.0.tar.gz
│   │   └── 1.2.0/
│   │       └── code-review-expert-1.2.0.tar.gz
│   └── pipeline-orchestrator/
│       └── 1.0.0/
│           └── pipeline-orchestrator-1.0.0.tar.gz
```

**上传流程**：
1. CLI 将 tar.gz 包作为 multipart 上传到 API
2. API 计算 SHA256 校验和
3. API 使用 MinIO SDK 上传到 `skills/{name}/{version}/{name}-{version}.tar.gz`
4. 上传成功后写入 `skill_versions.s3_key` 和 `checksum_sha256`

**下载流程**：
1. CLI 请求下载 API
2. API 生成 MinIO presigned URL（有效期 5 分钟）
3. API 返回 presigned URL 或直接流式传输
4. CLI 下载后本地校验 SHA256

**存储限制**：
- 单个 Skill 包大小上限：1MB（Skill 通常 < 100KB）
- MinIO 启用 SSE-S3 服务端加密

---

# 六、安全架构

## 6.1 认证流程

| 客户端 | 认证方式 | 说明 |
|--------|---------|------|
| CLI | Device Authorization Grant | 终端显示 URL+code → 浏览器登录 → CLI 轮询获取 token |
| Web | OIDC Authorization Code + PKCE | React 前端 → Keycloak 登录页 → 回调换 token |
| Claude Code | Bearer Token (API Key) | 通过 CLI 登录获取的 token 或 API Key |
| 匿名用户 | 无认证 | 仅可通过 Web 浏览公开 Skill 元数据，不可下载（引导登录） |

**Token 生命周期**：
- Access Token: 15 分钟
- Refresh Token: 30 天
- CLI 自动使用 Refresh Token 续期，过期后提示重新 `skillhub login`

**JWKS 缓存策略**：
- API 启动时拉取 Keycloak JWKS 公钥并缓存到内存
- 缓存有效期：1 小时（3600 秒）
- JWT 签名验证失败时主动刷新 JWKS 缓存（防止 Keycloak 密钥轮换后服务不可用）
- 刷新频率限制：最多每 30 秒刷新一次（防止恶意请求触发频繁刷新）

## 6.2 RBAC 权限矩阵

| 操作 | ADMIN | TEAM_LEAD | DEVELOPER | VIEWER | 未认证 |
|------|:-----:|:---------:|:---------:|:------:|:-----:|
| 浏览 Skill 列表 (Web) | ✅ | ✅ | ✅ | ✅ | ✅ |
| 搜索 Skill | ✅ | ✅ | ✅ | ✅ | ✅ |
| 查看 Skill 详情 | ✅ | ✅ | ✅ | ✅ | ✅ |
| 下载 Skill 包 | ✅ | ✅ | ✅ | ❌ | ❌ |
| 发布 Skill | ✅ | ✅ | ✅ | ❌ | ❌ |
| 更新自己的 Skill | ✅ | ✅ | ✅ | ❌ | ❌ |
| 管理他人 Skill | ✅ | ✅* | ❌ | ❌ | ❌ |
| 查看所有统计 | ✅ | ✅* | ❌ | ❌ | ❌ |
| 查看个人统计 | ✅ | ✅ | ✅ | ❌ | ❌ |
| 用户管理 | ✅ | ❌ | ❌ | ❌ | ❌ |
| 系统配置 | ✅ | ❌ | ❌ | ❌ | ❌ |

\* TEAM_LEAD 仅限本团队范围

## 6.3 安全措施

| 方面 | 措施 | 实现 |
|------|------|------|
| **传输安全** | 全链路 HTTPS（生产环境） | Nginx TLS 终止，内网 HTTP |
| **JWT 验证** | RS256 签名，Keycloak JWKS 端点获取公钥 | PyJWT + cryptography + JWKS 缓存 |
| **包完整性** | SHA256 全链路校验 | 上传计算 → PG 存储 → 下载验证 |
| **速率限制** | API: 100 req/min/user，下载: 30 req/min/user | Redis sliding window |
| **凭证存储** | OS keyring 优先，fallback `~/.skillhub/credentials.json`（权限 600） | Python keyring 库 |
| **输入校验** | Pydantic v2 严格模式 | 所有 API 入参经 Pydantic 校验 |
| **SQL 注入防护** | SQLAlchemy ORM 参数化查询 | 不使用原生 SQL 拼接 |
| **CORS** | 开发环境允许 `localhost:*`；生产环境限定部署域名。`allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*", "X-Request-ID"]` | FastAPI CORSMiddleware |
| **存储加密** | MinIO SSE-S3 服务端加密 | MinIO 配置 |

---

# 七、部署架构

## 7.1 Docker Compose 部署拓扑

```
                         ┌──────────────────────────────────┐
                         │          Nginx (:80/443)          │
                         │  TLS 终止 + 反向代理 + 静态资源   │
                         └───────┬──────────┬───────────────┘
                                 │          │
                    ┌────────────┘          └────────────┐
                    ▼                                    ▼
        ┌───────────────────┐              ┌────────────────────┐
        │ SkillHub API      │              │ SkillHub Web       │
        │ FastAPI (:8100)   │              │ Vite/Nginx (:3000) │
        │                   │              │ React SPA           │
        └───┬───┬───┬───────┘              └────────────────────┘
            │   │   │
    ┌───────┘   │   └───────┐
    ▼           ▼           ▼
┌──────────┐ ┌──────┐ ┌──────────┐
│PostgreSQL│ │MinIO │ │  Redis   │
│ (:25432) │ │(:29000)│ │ (:26379) │
│ 元数据   │ │ S3包  │ │  缓存   │
│ +FTS     │ │      │ │  +排行  │
└──────────┘ └──────┘ └──────────┘
                         │
               ┌─────────┘
               ▼
        ┌──────────────┐
        │  Keycloak    │
        │  (:28080)    │
        │  OIDC + RBAC │
        └──────────────┘
```

**Docker Compose 服务清单**：

```yaml
services:
  # 基础设施
  skillhub-postgres:
    image: postgres:16-alpine
    ports: ["25432:5432"]
    volumes: [skillhub-pgdata:/var/lib/postgresql/data]
    environment:
      POSTGRES_DB: skillhub
      POSTGRES_USER: skillhub
    healthcheck:
      test: pg_isready -U skillhub

  skillhub-redis:
    image: redis:7-alpine
    ports: ["26379:6379"]
    healthcheck:
      test: redis-cli ping

  skillhub-minio:
    image: minio/minio:RELEASE.2024-11-07T00-52-20Z
    ports: ["29000:9000", "29001:9001"]
    command: server /data --console-address ":9001"
    volumes: [skillhub-minio-data:/data]
    healthcheck:
      test: mc ready local

  skillhub-keycloak:
    image: quay.io/keycloak/keycloak:24.0
    ports: ["28080:8080"]
    command: start-dev --import-realm
    volumes: [./keycloak/realm-export.json:/opt/keycloak/data/import/realm.json]
    environment:
      KEYCLOAK_ADMIN: admin
    healthcheck:
      test: curl -f http://localhost:8080/health/ready

  # 应用
  skillhub-api:
    build: ./skillhub-api
    ports: ["8100:8100"]
    depends_on:
      skillhub-postgres: { condition: service_healthy }
      skillhub-redis: { condition: service_healthy }
      skillhub-minio: { condition: service_healthy }
      skillhub-keycloak: { condition: service_healthy }
    environment:
      DATABASE_URL: postgresql+asyncpg://skillhub:***@skillhub-postgres:5432/skillhub
      REDIS_URL: redis://skillhub-redis:6379/0
      MINIO_ENDPOINT: skillhub-minio:9000
      KEYCLOAK_URL: http://skillhub-keycloak:8080

  skillhub-web:
    build: ./skillhub-web
    ports: ["3000:80"]
    depends_on: [skillhub-api]

  # 反向代理（生产部署必选，开发环境可选）
  skillhub-nginx:
    image: nginx:1.27-alpine
    ports: ["80:80", "443:443"]
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/certs:/etc/nginx/certs:ro   # 生产环境 TLS 证书
    depends_on: [skillhub-api, skillhub-web]
    profiles: ["production"]                 # 仅 --profile production 时启动

volumes:
  skillhub-pgdata:
  skillhub-minio-data:
```

> **Nginx 说明**：开发环境直接通过宿主机端口访问各服务；生产环境通过 `docker compose --profile production up` 启用 Nginx，统一 TLS 终止和反向代理。

## 7.2 端口规划

| 服务 | 容器端口 | 宿主机端口 | 说明 |
|------|---------|-----------|------|
| SkillHub API | 8100 | 8100 | FastAPI 应用 |
| SkillHub Web | 80 | 3000 | React SPA (Nginx 静态) |
| PostgreSQL | 5432 | 25432 | 避免与 AMR PG 冲突 |
| Redis | 6379 | 26379 | 避免与 AMR Redis 冲突 |
| MinIO API | 9000 | 29000 | S3 兼容 API |
| MinIO Console | 9001 | 29001 | Web 管理界面 |
| Keycloak | 8080 | 28080 | 避免与 AMR Keycloak 冲突 |

> 端口规划采用 25xxx~29xxx 段，与 AMR 项目的 5xxx~8xxx 段完全隔离。

## 7.3 可观测性

| 维度 | 工具 | 说明 |
|------|------|------|
| **日志** | structlog → stdout → Docker logs | 结构化 JSON 日志，每条含 request_id、user_id、时间戳 |
| **健康检查** | FastAPI `/health` 端点 | 返回 DB/Redis/MinIO/Keycloak 连通性状态 |
| **指标** | FastAPI 内置 `/metrics` (Prometheus 格式) | 请求计数、延迟直方图、错误率 |
| **追踪** | request_id 透传（HTTP Header `X-Request-ID`） | Phase 2 引入 OpenTelemetry |
| **API 文档** | FastAPI Swagger UI (`/docs`) + ReDoc (`/redoc`) | 自动生成的 OpenAPI 3.1 文档 |

---

# 八、技术组件与子系统映射

| 技术组件 | 版本 | 映射子系统 | 职责 |
|---------|------|-----------|------|
| **FastAPI** | 0.115+ | SS-API | Web 框架，路由、中间件、依赖注入 |
| **SQLAlchemy** | 2.0+ | SS-API, SS-INFRA | ORM 数据访问，async session |
| **Alembic** | 1.13+ | SS-INFRA | 数据库迁移管理 |
| **Pydantic** | 2.0+ | SS-API, SS-PKG | 数据校验、序列化、配置管理 |
| **PostgreSQL** | 16 | SS-INFRA | 结构化数据 + 全文搜索(tsvector+GIN) |
| **Redis** | 7 | SS-INFRA | 缓存 + 排行榜(Sorted Set) + 速率限制 |
| **MinIO** | RELEASE.2024-11-07 | SS-INFRA | Skill 包对象存储 (S3 兼容) |
| **Keycloak** | 24.0 | SS-AUTH | OIDC 认证 + RBAC 角色管理 |
| **PyJWT** | 2.9+ | SS-AUTH | JWT RS256 签名验证 |
| **cryptography** | 43.0+ | SS-AUTH | RSA 公钥解析（配合 PyJWT JWKS 验证） |
| **structlog** | 24.0+ | SS-API | 结构化 JSON 日志（request_id/user_id 自动注入） |
| **Click** | 8.1+ | SS-CLI | CLI 框架，命令解析 |
| **Rich** | 13.0+ | SS-CLI | 终端美化输出（表格/树/进度条） |
| **httpx** | 0.27+ | SS-CLI | 异步 HTTP 客户端 |
| **keyring** | 25.0+ | SS-CLI | OS 级凭证安全存储 |
| **python-semver** | 3.0+ | SS-DEP | 语义版本解析与匹配 |
| **graphlib** | stdlib | SS-DEP | DAG 拓扑排序（循环检测） |
| **tarfile** | stdlib | SS-PKG | tar.gz 打包/解包 |
| **hashlib** | stdlib | SS-PKG | SHA256 校验和计算 |
| **jsonschema** | 4.23+ | SS-PKG | skill.json schema 校验 |
| **React** | 19 | SS-WEB | UI 渲染框架 |
| **TypeScript** | 5.5+ | SS-WEB | 类型安全 |
| **Vite** | 6 | SS-WEB | 构建工具 |
| **Ant Design** | 5.x | SS-WEB | 企业级 UI 组件库 |
| **React Query** | 5.x | SS-WEB | 服务端状态管理 |
| **Zustand** | 5.x | SS-WEB | 客户端状态管理 |
| **react-markdown** | latest | SS-WEB | README Markdown 渲染 |
| **@ant-design/charts** | latest | SS-WEB | 下载趋势图 + 依赖关系图 |

---

# 九、架构决策记录（ADR）

## ADR-01: 选择 FastAPI 而非 Django/Flask

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | 需要高性能异步 API 框架，支持自动 OpenAPI 文档生成 |
| **决策** | 使用 FastAPI 0.115+ |
| **理由** | (1) 原生 async/await 支持，适合 I/O 密集型的包上传/下载场景 (2) Pydantic v2 自动请求校验和文档生成 (3) 自动生成 OpenAPI 3.1 规范，CLI/Web 可基于规范开发 (4) 性能远优于 Django REST Framework |
| **替代方案** | Django + DRF（过重）、Flask + marshmallow（无原生异步）|
| **后果** | 需要手动管理数据库迁移（Alembic），无 Django admin 开箱即用 |

## ADR-02: PostgreSQL 原生全文搜索 vs Elasticsearch

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | Skill 搜索需要覆盖 name、display_name、description、tags 四个字段 |
| **决策** | Phase 1 使用 PostgreSQL tsvector + GIN 索引 |
| **理由** | (1) 减少运维复杂度（不额外部署 ES） (2) Skill 总量预计 < 10,000，PG FTS 性能完全满足 (3) 权重搜索（name 'A' > description 'B'）满足相关性排序需求 (4) 中文搜索通过 `simple` 分词器 + `ILIKE` 补充可用 |
| **替代方案** | Elasticsearch（全文搜索更强）、MeiliSearch（轻量） |
| **后果** | 中文分词能力有限，Phase 2+ 可引入 `pg_jieba` 或升级为 ES |
| **触发迁移条件** | Skill 数量超过 10,000 或搜索响应超过 500ms |

## ADR-03: Redis Sorted Set 排行榜 vs 数据库聚合

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | 热门 Skill 排行需要实时更新，首页加载需要快速响应 |
| **决策** | 使用 Redis Sorted Set 维护下载量排行榜 |
| **理由** | (1) ZINCRBY 原子操作实时更新下载计数 (2) ZREVRANGE 获取 Top-N 时间复杂度 O(log(N)+M) (3) 避免每次请求都聚合 download_logs 表 |
| **替代方案** | 数据库 `download_count` 字段 + ORDER BY |
| **后果** | Redis 与 PG 的 download_count 需要定期同步（定时任务每 5 分钟） |

## ADR-04: 依赖解析在服务端 vs 客户端

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | 依赖解析需要查询注册中心的版本信息，可在 CLI 端或 API 端执行 |
| **决策** | 服务端解析（API `/api/v1/skills/resolve` 端点） |
| **理由** | (1) 服务端拥有完整的版本数据库，避免 CLI 多次网络往返 (2) 冲突检测需要全局视角 (3) 循环依赖检测需要完整依赖图 (4) CLI 端只需展示解析结果和确认安装 |
| **替代方案** | CLI 端解析（需要多次 API 调用获取每个依赖的版本列表） |
| **后果** | API 需要处理潜在的大规模递归解析（限制最大深度 10 层） |

## ADR-05: Skill 包使用 tar.gz vs OCI/npm 格式

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | Skill 本质是 Markdown 文档集合，需要选择打包格式 |
| **决策** | 使用 tar.gz + SHA256 校验和 |
| **理由** | (1) Skill 内容简单（SKILL.md + skill.json + references/），无需复杂容器格式 (2) tar.gz 跨平台兼容，Python 标准库原生支持 (3) SHA256 提供足够的完整性保证 (4) 包大小通常 < 100KB，tar.gz 压缩效率足够 |
| **替代方案** | OCI artifact（过重）、npm tarball（需要 npm 生态）、zip（无流式解压） |
| **后果** | 不支持增量更新，每次安装下载完整包（但包很小影响不大） |

## ADR-06: 单体部署 vs 微服务

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | Phase 1 需要快速交付 MVP，但后续可能扩展 |
| **决策** | Phase 1 模块化单体（所有后端 Service 在同一 FastAPI 进程），预留微服务拆分边界 |
| **理由** | (1) 4 周 MVP 时间约束，单体开发效率最高 (2) 初期用户量有限（< 100 用户），单实例足够 (3) Service 层接口隔离，后续可按模块拆分为独立服务 (4) Docker Compose 单节点部署，运维复杂度低 |
| **替代方案** | 直接微服务（API Gateway + 独立服务） |
| **后果** | 后续扩展时需要拆分服务、引入 API Gateway、处理分布式事务 |
| **拆分触发条件** | 并发用户 > 500 或团队 > 3 人并行开发 |

## ADR-07: Keycloak 共享实例 vs 独立实例

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | AMR 项目已有 Keycloak 实例（端口 18080），SkillHub 需要独立认证 |
| **决策** | 独立 Keycloak 实例（端口 28080） |
| **理由** | (1) SkillHub 是独立产品，不应耦合 AMR 基础设施 (2) Realm 配置差异大（AMR 6 角色 vs SkillHub 4 角色）(3) 独立部署支持 SkillHub 单独上线/下线 |
| **替代方案** | 共享 AMR Keycloak 实例，新建 `skillhub` Realm |
| **后果** | 多一个 Keycloak 容器的资源开销（约 512MB 内存），但保证了部署独立性 |

## ADR-08: 依赖解析器方案

| 项目 | 内容 |
|------|------|
| **状态** | 已决定 |
| **背景** | Skill 依赖管理需要 DAG 拓扑排序、semver 版本匹配、循环检测、冲突检测能力 |
| **决策** | 自建：Python 标准库 graphlib（DAG 拓扑排序）+ python-semver（版本匹配）+ 自定义冲突检测逻辑 |
| **理由** | (1) Skill 依赖场景远简于 pip/poetry（无编译、无平台差异、无虚拟环境），自建 500 行即可覆盖 (2) graphlib 是 Python 3.9+ 标准库，TopologicalSorter 自带 CycleError 循环检测 (3) python-semver 3.0+ 提供 Version.match() 完整 semver 范围匹配 (4) 可控性强，便于定制 Skill 特有的可选依赖/冲突报告策略 |
| **替代方案** | 复用 pip resolver（依赖 pip 内部 API，不稳定）、poetry solver（SAT 求解器，对 Skill 场景过重）、packaging 库的 SpecifierSet（可作为 python-semver 补充） |
| **后果** | 需要自行维护解析器代码，但逻辑简单（预计 < 500 行），维护成本低 |
| **触发迁移条件** | 依赖深度超过 10 层，或出现复杂的菱形依赖冲突场景需 SAT 求解 |

---

# 十、扩展预留

## 10.1 Phase 2 扩展点

| 功能 | 架构预留 | 扩展方式 |
|------|---------|---------|
| 评论评分系统 | `skills.avg_rating` 字段已预留 | 新增 `reviews` 表 + ReviewService |
| 用户主页 | `users` 表已包含完整字段 | 新增 Profile 页面 + 个人统计 API |
| 排行榜 | Redis Sorted Set 已就绪 | 新增 Leaderboard API + 前端页面 |
| Git 仓库导入 | — | 新增 ImportService + GitHub API 集成 |
| Skillset 合集 | — | 新增 `skillsets` 表 + 关联表 |

## 10.2 Phase 3 扩展点

| 功能 | 架构预留 | 扩展方式 |
|------|---------|---------|
| 多租户 | `skills.visibility` 字段已预留 | 新增 `organizations`/`teams` 表 + 租户隔离中间件 |
| 审批工作流 | — | 新增 `publish_requests` 表 + 状态机 |
| 审计日志 | — | 新增 `audit_logs` 表 + 事件拦截器 |
| RBAC 管理 UI | Keycloak Admin API 已可用 | 新增 Admin 页面 + Keycloak API 代理 |

## 10.3 Phase 4+ 扩展点

| 功能 | 架构预留 | 扩展方式 |
|------|---------|---------|
| 非 Markdown 组件 | `skill_meta` JSONB 字段可扩展 | skill.json 新增 `type` 字段，PackageService 增加 Hook/MCP 处理 |
| AI 推荐 | download_logs 数据基础已有 | 新增 RecommendationService + 协同过滤 |
| 更多 Agent 平台 | Agent 类型枚举可扩展 | SS-PKG 新增格式转换器 |
| Release Channel | — | `skill_versions` 新增 `channel` 字段（stable/beta/canary）|

---

# 附录

## A. 与 PRD 用户故事的追溯矩阵

| 用户故事 | 涉及子系统 | 主要实现位置 |
|---------|-----------|-------------|
| US-101 发布 Skill | SS-API, SS-CLI, SS-PKG, SS-INFRA | API: skills.py / CLI: publish.py |
| US-102 发布新版本 | SS-API, SS-CLI, SS-PKG, SS-INFRA | API: versions.py / CLI: publish.py |
| US-103 包格式规范 | SS-PKG, SS-CLI | PKG: skill.json schema / CLI: init_cmd.py |
| US-201 全文搜索 | SS-API, SS-CLI, SS-INFRA | API: skills.py / PostgreSQL FTS: tsvector+GIN |
| US-202 浏览市场 | SS-WEB, SS-API | Web: Home/ / API: skills.py |
| US-203 查看详情 | SS-WEB, SS-CLI, SS-API | Web: SkillDetail/ / CLI: info.py |
| US-301 安装到 Cursor | SS-CLI, SS-PKG, SS-API, SS-INFRA | CLI: install.py / PKG: convert_to_cursor |
| US-302 安装到 Claude | SS-CLI, SS-PKG | CLI: install.py / PKG: convert_to_claude |
| US-303 Agent 自动检测 | SS-CLI | CLI: agent_detector.py |
| US-304 更新 Skill | SS-CLI, SS-API | CLI: update.py |
| US-305 列出已安装 | SS-CLI | CLI: list_cmd.py |
| US-306 卸载 Skill | SS-CLI | CLI: uninstall.py |
| US-351 声明依赖 | SS-PKG, SS-API, SS-DEP, SS-INFRA | PKG: validate / DEP: cycle detect |
| US-352 级联安装 | SS-CLI, SS-DEP, SS-API | CLI: install.py / DEP: resolve |
| US-353 依赖树查看 | SS-CLI, SS-WEB, SS-DEP, SS-API | CLI: deps.py / Web: DependencyGraph |
| US-354 依赖感知卸载 | SS-CLI, SS-DEP | CLI: uninstall.py / DEP: find_dependents |
| US-355 依赖冲突检测 | SS-DEP, SS-CLI, SS-API | DEP: check_consistency / CLI: check.py |
| US-307 检查过期 Skill | SS-CLI, SS-API | CLI: outdated.py / 比对 .installed.json 与远程版本 |
| US-501 marketplace.json | SS-API, SS-INFRA | API: marketplace.py |
| US-502 Claude Code 原生安装 | SS-API | API: marketplace.py |
| US-601 CLI 登录 | SS-CLI, SS-AUTH | CLI: login.py / AUTH: Device Grant |
| US-602 Web 登录 | SS-WEB, SS-AUTH | Web: Login/ / AUTH: OIDC+PKCE |
| US-603 RBAC 权限 | SS-AUTH, SS-API | AUTH: Keycloak roles / API: middleware |
| US-701 记录下载事件 | SS-API, SS-INFRA | API: skills.py / Infra: download_logs |
| US-702 查看下载统计 | SS-WEB, SS-CLI, SS-API, SS-INFRA | Web: DownloadChart / CLI: info.py |
