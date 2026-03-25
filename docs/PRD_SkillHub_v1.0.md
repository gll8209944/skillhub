# SkillHub - 企业级 AI Skill 社区平台

## 产品需求文档 (PRD) v1.0

| 字段 | 内容 |
|------|------|
| **文档版本** | 1.0 |
| **产品名称** | SkillHub |
| **创建日期** | 2026-03-22 |
| **产品负责人** | 郭林林 |
| **状态** | Draft |
| **目标发布** | Phase 1 MVP: 2026-04-15 |

---

## 1. 执行摘要

SkillHub 是一个面向企业开发团队的 AI Skill 社区平台，旨在解决当前 AI 编码助手（Cursor、Claude Code 等）的 Skill 资产分散管理问题。随着 AI 编码助手在开发流程中的普及，团队积累了大量定制化 Skill（如代码评审、架构设计、测试生成等），但缺乏统一的注册、版本化、分发和质量反馈机制。

SkillHub 总体规划包含四类能力方向：**Skill 注册中心**（统一的元数据管理和版本化存储）、**依赖管理引擎**（声明式依赖 + 级联安装 + 冲突检测，一个大 Skill 可自动拉取所有关联的小 Skill）、**CLI 分发工具**（一条命令完成搜索、安装和发布，自动适配 Cursor 和 Claude Code 两种格式）、以及**社区反馈系统**（Phase 1 提供下载统计与基础趋势分析，评分评论在后续阶段引入）。平台采用 FastAPI + React + PostgreSQL 技术栈，通过 Keycloak 实现企业级 OIDC 认证和 RBAC 权限管理，支持云端独立部署；多组织 / 多团队隔离与可见性治理放在 Phase 3 演进。

Phase 1 MVP 聚焦核心分发闭环：开发者可以通过 CLI 发布 Skill（含依赖声明）、搜索发现、一键安装到本地项目（自动解析和安装依赖链），Web 前端提供市场浏览、详情展示和依赖关系可视化。Phase 1 不包含评论评分、多组织 / 多团队隔离、审批工作流和 AI 推荐等治理增强能力，相关能力在后续阶段逐步引入。

---

## 2. 问题陈述

### 2.1 当前痛点

**Skill 资产管理碎片化**：团队在 `.cursor/skills/`、`~/.cursor/skills/`、`~/.claude/plugins/cache/` 等多个位置分散存放 Skill 文件，缺乏统一的注册中心。新团队成员无法快速发现和获取团队已有的优质 Skill。

**跨 Agent 兼容性差**：Cursor 使用 `.cursor/skills/<name>/SKILL.md` 格式，Claude Code 使用 `.claude-plugin/plugin.json` + `marketplace.json` 格式。同一个 Skill 需要手动适配两种结构，工作重复且易出错。

**无版本管理与质量反馈**：Skill 通过文件复制或 Git 仓库共享，缺乏语义版本控制。团队无法了解哪些 Skill 被广泛使用、哪些质量高、哪些已过时。

**分发效率低**：安装一个 Skill 需要手动克隆仓库、复制文件到正确目录、处理依赖关系。缺乏类似 `npm install` 或 `pip install` 的一键安装体验。

**Skill 依赖关系无法管理**：复杂的编排型 Skill（如 `pipeline-orchestrator`）依赖多达 18 个子 Skill，但这种依赖关系只存在于 SKILL.md 的文本描述中，没有机器可读的声明和自动解析机制。安装一个大 Skill 需要手动逐个安装所有依赖，遗漏任何一个都会导致运行失败。

**缺乏企业治理能力**：没有发布审批流程、权限控制和审计追踪，无法满足企业对工具质量和安全性的管控要求。

### 2.2 市场背景

2025-2026 年间，AI Skill 分发生态快速发展：
- **Anthropic 官方**发布了 Claude Code Plugin Marketplace（`marketplace.json` + GitHub 分发），支持 Skill、Agent、Hook、MCP Server、LSP Server 五种组件类型
- **PRPM**（7,500+ packages）支持 13+ 个 Agent 平台，12 种包子类型（skill/agent/rule/hook/mcp/workflow 等），提供跨格式转换安装（`--as cursor`）
- **agent-skills-cli**（175,000+ skills）覆盖 45 个 Agent 平台，支持 Git/npm 多源安装、glob 批量安装
- **Agent Skills Hub**（3,451+ skills）以安全优先评估见长，提供 Skillset 合集功能
- **ClaudeSkills**、**Cursor Skills Marketplace** 等第三方市场提供 Web 浏览和搜索

这些平台的共同局限：**均面向公共社区，不提供企业级 SSO/RBAC、审批工作流、多租户隔离、完全私有部署能力**。此外，除 Anthropic 官方和 PRPM 外，大多数平台仅支持 Markdown 格式的 Skill，不支持 Hook、MCP Server 等非 Markdown 组件的分发。

> 详细竞品功能对比见 [附录 14.1 竞品深度对比分析](#141-竞品深度对比分析)。

---

## 3. 目标与目的

### 3.1 产品愿景

成为企业团队管理和分发 AI Skill 资产的首选平台，让每一个高质量 Skill 都能被正确的人在正确的时间发现和使用。

### 3.2 业务目标

| 目标 | 描述 | 优先级 |
|------|------|--------|
| **OBJ-1** | 建立统一的 Skill 注册中心，消除碎片化管理 | P0 |
| **OBJ-2** | 提供一键安装体验，降低 Skill 获取成本 | P0 |
| **OBJ-3** | 支持 Cursor + Claude Code 双平台兼容分发 | P0 |
| **OBJ-4** | 建立使用统计和反馈机制，推动质量提升 | P1 |
| **OBJ-5** | 提供企业级认证和权限管理 | P1 |
| **OBJ-6** | 支持评论评分和社区互动（Phase 2） | P2 |
| **OBJ-7** | 实现发布审批工作流（Phase 3） | P2 |

### 3.3 非目标

- 不替代 Anthropic 官方 Plugin Marketplace（SkillHub 是企业私有补充）
- 不提供 Skill 的在线编辑/IDE 功能
- 不支持非 Markdown 格式的 Skill（如二进制插件）
- Phase 1 不实现评论、审批、AI 推荐功能

---

## 4. 用户画像

### 4.1 Skill 开发者 (Developer / Publisher)

| 属性 | 描述 |
|------|------|
| **角色** | 高级开发工程师、架构师、DevOps 工程师 |
| **日常工具** | Cursor IDE、Claude Code、Git、终端 |
| **动机** | 将个人积累的优质 Skill 分享给团队，获得认可和反馈 |
| **痛点** | 手动复制文件分享 Skill 效率低；不知道自己的 Skill 被多少人使用 |
| **技术水平** | 熟悉命令行工具，了解 SKILL.md 格式 |

### 4.2 Skill 消费者 (Consumer / Installer)

| 属性 | 描述 |
|------|------|
| **角色** | 初中级开发工程师、新入职成员 |
| **日常工具** | Cursor IDE、终端 |
| **动机** | 快速获取团队推荐的最佳实践 Skill，提升开发效率 |
| **痛点** | 不知道团队有哪些可用 Skill；手动安装步骤繁琐；不知道该选哪个版本 |
| **技术水平** | 基本命令行操作能力 |

### 4.3 团队管理员 (Team Lead / Admin)

| 属性 | 描述 |
|------|------|
| **角色** | 技术经理、团队负责人 |
| **日常工具** | Web 管理界面 |
| **动机** | 了解团队 Skill 使用情况，推广优质实践，管控质量 |
| **痛点** | 缺乏对 Skill 使用数据的可见性；无法管控不合规的 Skill |
| **技术水平** | Web 操作为主，基本命令行能力 |

### 4.4 平台管理员 (Super Admin)

| 属性 | 描述 |
|------|------|
| **角色** | 运维工程师、平台架构师 |
| **日常工具** | Docker、Keycloak 管理界面、数据库客户端 |
| **动机** | 确保平台稳定运行，管理组织和用户权限 |
| **痛点** | 需要低运维成本的自部署方案 |
| **技术水平** | 高级 |

---

## 5. 用户故事与功能需求

### 5.1 核心功能 - Skill 注册与发布

#### US-101: 发布 Skill 到注册中心

```
作为 Skill 开发者，
我想要通过 CLI 命令将本地 Skill 发布到中央注册中心，
以便团队其他成员可以发现和使用我的 Skill。

验收标准：
- 执行 `skillhub publish ./my-skill/` 成功上传包含 skill.json + SKILL.md 的 tar.gz 包
- 系统验证 skill.json 格式和必填字段（name, version, description）
- 系统计算 SHA256 校验和并存储到数据库
- Skill 包上传至 MinIO 对象存储
- 发布成功后返回 Skill URL 和版本号
- 同名同版本重复发布返回 409 Conflict
```

#### US-102: 发布新版本

```
作为 Skill 开发者，
我想要为已发布的 Skill 提交新版本，
以便用户获取最新的改进。

验收标准：
- 执行 `skillhub publish . --version 1.1.0` 创建新版本
- 新版本号必须大于当前最新版本（semver 校验）
- 支持 changelog 描述（--changelog "修复了搜索逻辑"）
- 旧版本仍可下载（版本历史保留）
```

#### US-103: Skill 包格式规范

```
作为 Skill 开发者，
我想要一个清晰的 Skill 包格式规范，
以便我知道如何正确组织文件结构。

验收标准：
- skill.json 包含必填字段：name（kebab-case）、version（semver）、description
- skill.json 包含可选字段：displayName、author、category、tags、compatibility、dependencies、license
- SKILL.md 支持 YAML front matter 元数据
- references/ 目录下的 .md 文件作为辅助参考被一并打包
- CLI 提供 `skillhub init` 命令生成标准包骨架
```

### 5.2 核心功能 - 搜索与发现

#### US-201: 全文搜索 Skill

```
作为 Skill 消费者，
我想要通过关键词搜索可用的 Skill，
以便快速找到满足需求的工具。

验收标准：
- 执行 `skillhub search "code review"` 返回匹配结果列表
- 搜索范围覆盖 name、display_name、description、tags
- 结果按相关性排序（name 匹配权重最高）
- 支持 --category、--tag 筛选
- 支持 --sort 排序（downloads、newest）
- 结果以表格格式展示（NAME、VERSION、DOWNLOADS、DESCRIPTION）
```

#### US-202: 浏览 Skill 市场

```
作为 Skill 消费者，
我想要在 Web 界面浏览所有可用 Skill，
以便发现我不知道的有用工具。

验收标准：
- 首页展示热门 Skill 卡片网格（下载量排序前 12）
- 支持分类侧边栏筛选（code-quality、devops、testing、documentation、architecture 等）
- 支持搜索栏即时搜索
- 展示统计概览（Skill 总数、总下载量、贡献者数）
- 每个 Skill 卡片展示：名称、简介、下载数、标签、作者头像
```

#### US-203: 查看 Skill 详情

```
作为 Skill 消费者，
我想要查看某个 Skill 的完整详情，
以便决定是否安装使用。

验收标准：
- CLI: `skillhub info <name>` 展示描述、版本列表、下载量、安装命令
- Web: 详情页渲染 README.md 内容
- 展示版本历史和变更日志
- 展示安装命令（Cursor 和 Claude Code 两种）并支持一键复制
- 展示下载趋势迷你图（最近 30 天）
- 展示兼容性标记（Cursor / Claude Code 图标）
- 展示元数据（作者、许可证、仓库链接、标签、文件大小）
```

### 5.3 核心功能 - 安装与更新

#### US-301: 安装 Skill 到 Cursor

```
作为 Skill 消费者，
我想要一条命令将 Skill 安装到当前 Cursor 项目，
以便立即在 IDE 中使用。

验收标准：
- 执行 `skillhub install <name>` 自动下载并解包到 .cursor/skills/<name>/
- 安装目标包含 SKILL.md 和 references/ 目录
- 写入 .installed.json 记录来源、版本、安装时间
- 支持 --global 安装到 ~/.cursor/skills/<name>/
- 支持 `skillhub install <name>@<version>` 指定版本
- 安装完成后输出确认信息和使用提示
```

#### US-302: 安装 Skill 到 Claude Code

```
作为 Skill 消费者，
我想要将 Skill 安装为 Claude Code 兼容的 plugin 格式，
以便在 Claude Code 中也能使用相同的 Skill。

验收标准：
- 执行 `skillhub install <name> --agent claude-code` 
- 自动生成或更新 `.claude-plugin/plugin.json`（包含 name、version、description）
- 将 Skill 安装到 `.claude-plugin/skills/<name>/SKILL.md`
- 结构符合 Anthropic 官方 plugin 规范
- 支持 --global 安装到 ~/.claude/plugins/<name>/
```

#### US-303: 项目级 Agent 格式自动检测

```
作为 Skill 消费者，
我想要 CLI 根据当前项目目录下的标志文件自动判断 Skill 安装格式，
以便不需要手动指定 --agent 参数。

检测原理：
  CLI 在当前工作目录（项目根目录）下扫描特征文件/目录来判断目标格式，
  这是文件系统级的探测，不依赖操作系统级的软件安装检测。

检测规则（按优先级）：

  信号 1: 项目下存在 .cursor/ 目录
    → 判定: Cursor 项目
    → 安装位置: .cursor/skills/<name>/SKILL.md（项目级）
    → 备选: ~/.cursor/skills/<name>/SKILL.md（用户级，--global）

  信号 2: 项目下存在 .claude/ 目录 或 CLAUDE.md 文件
    → 判定: Claude Code 项目
    → 安装位置: `.claude-plugin/skills/<name>/SKILL.md`，并维护 `.claude-plugin/plugin.json`

  信号 3: 两者都存在（如 AMR 项目同时有 .cursor/ 和 CLAUDE.md）
    → 行为: 交互式提示用户选择，或使用 --agent cursor / --agent claude-code 指定
    → 支持 --agent all 同时安装到两种格式

  信号 4: 都不存在（首次使用或非 AI 项目）
    → 默认: Cursor 格式，自动创建 .cursor/skills/ 目录
    → 提示: "未检测到 AI Agent 项目结构，将使用 Cursor 格式安装"

验收标准：
- 在含 .cursor/ 的项目中执行 skillhub install 自动选择 Cursor 格式
- 在含 .claude/ 或 CLAUDE.md 的项目中自动选择 Claude Code 格式
- 两者共存时提示用户选择（AskQuestion 风格的交互）
- --agent 参数可覆盖自动检测结果
- skillhub install --agent all <name> 同时安装两种格式
- 检测结果在 install 输出中明确显示（如 "Detected: Cursor project"）
```

#### US-304: 更新已安装的 Skill

```
作为 Skill 消费者，
我想要更新已安装的 Skill 到最新版本，
以便获取最新改进。

验收标准：
- 执行 `skillhub update` 检查所有已安装 Skill 的更新
- 执行 `skillhub update <name>` 更新指定 Skill
- 显示当前版本和可用最新版本的对比
- 更新前显示变更日志让用户确认
- 支持 --yes 跳过确认直接更新
```

#### US-305: 列出已安装的 Skill

```
作为 Skill 消费者，
我想要查看当前项目和全局已安装的所有 Skill，
以便管理本地 Skill 资产。

验收标准：
- 执行 `skillhub list` 列出当前项目的已安装 Skill
- 执行 `skillhub list --global` 列出全局已安装 Skill
- 显示 NAME、VERSION、INSTALLED_AT、SOURCE
- 标记有可用更新的 Skill（显示 UPDATE AVAILABLE）
```

#### US-306: 卸载 Skill

```
作为 Skill 消费者，
我想要卸载不再需要的 Skill，
以便保持项目整洁。

验收标准：
- 执行 `skillhub uninstall <name>` 删除对应目录和安装记录
- 卸载前提示确认
- 支持 --yes 跳过确认

注：依赖感知的增强卸载行为见 US-354（检查反向依赖、--prune 孤立依赖清理）。
```

#### US-307: 检查过期 Skill

```
作为 Skill 消费者，
我想要查看哪些已安装的 Skill 有可用的新版本，
以便及时获取最新改进。

验收标准：
- 执行 `skillhub outdated` 列出所有有可用更新的已安装 Skill
- 显示 NAME、CURRENT、LATEST、CHANGELOG 摘要
- 结合 .installed.json 本地记录和远程 API 版本比对
- 无过期 Skill 时输出 "All skills are up to date"
```

### 5.4 核心功能 - 依赖管理与级联安装

#### US-351: 声明 Skill 依赖

```
作为 Skill 开发者，
我想要在 skill.json 中声明我的 Skill 依赖的其他 Skill，
以便安装者自动获取完整的依赖链。

验收标准：
- skill.json 支持 dependencies 字段，格式为 {"skill-name": "version-range"}
- 支持精确版本（"1.2.0"）、范围（">=1.0.0"）、最新（"latest"）
- 支持 optionalDependencies 声明可选依赖（如 ux-audit-runner 仅前端项目需要）
- `skillhub publish` 时校验所有声明的依赖在注册中心存在
- 循环依赖检测：A→B→A 时报错拒绝发布
```

示例 — `pipeline-orchestrator` 的 skill.json：

```json
{
  "name": "pipeline-orchestrator",
  "version": "1.0.0",
  "displayName": "全流程编排器",
  "description": "串联 P1~P8 全链路的开发流水线编排器",
  "dependencies": {
    "incose-se-traceability": ">=1.0.0",
    "prd-generator": ">=1.0.0",
    "se-workflow-master": ">=1.0.0",
    "tech-architecture-review": ">=1.0.0",
    "tech-stack-blueprint": ">=1.0.0",
    "execution-plans": ">=1.0.0",
    "executing-plans": ">=1.0.0",
    "se-doc-gen-and-review": ">=1.0.0",
    "phodal-auto-dev-test-gen": ">=1.0.0",
    "git-feature-commit": ">=1.0.0",
    "feature-ci-gate": ">=1.0.0",
    "integration-test-runner": ">=1.0.0",
    "code-reviewer": ">=1.0.0",
    "pr-creator": ">=1.0.0"
  },
  "optionalDependencies": {
    "doc-coauthoring": ">=1.0.0",
    "dev-environment-bootstrap": ">=1.0.0",
    "ux-audit-runner": ">=1.0.0",
    "technical-launch-planner": ">=1.0.0"
  }
}
```

#### US-352: 级联安装依赖

```
作为 Skill 消费者，
我想要安装一个 Skill 时自动安装它的所有依赖，
以便不需要手动逐个安装 18 个关联 Skill。

验收标准：
- `skillhub install pipeline-orchestrator` 自动解析并安装所有 dependencies
- 安装前显示依赖树和总计将安装的 Skill 数量，等待用户确认
- optionalDependencies 单独列出并提示是否安装
- 已安装的依赖自动跳过（版本满足时）
- 已安装但版本不满足时提示是否升级
- 支持 --no-deps 跳过依赖安装
- 支持 --include-optional 安装所有可选依赖
```

CLI 交互示例：

```bash
$ skillhub install pipeline-orchestrator

  Resolving dependencies...

  pipeline-orchestrator@1.0.0
  ├── incose-se-traceability@1.2.0
  ├── prd-generator@1.0.0
  ├── se-workflow-master@1.1.0
  ├── tech-architecture-review@1.0.0
  ├── tech-stack-blueprint@1.0.0
  ├── execution-plans@1.0.0
  ├── executing-plans@1.0.0
  ├── se-doc-gen-and-review@1.0.0
  ├── phodal-auto-dev-test-gen@1.0.0
  ├── git-feature-commit@1.0.0
  ├── feature-ci-gate@1.0.0
  ├── integration-test-runner@1.0.0
  ├── code-reviewer@1.0.0
  └── pr-creator@1.0.0

  14 dependencies will be installed (total 156 KB)

  Optional dependencies (not installed by default):
    doc-coauthoring@1.0.0, dev-environment-bootstrap@1.0.0,
    ux-audit-runner@1.0.0, technical-launch-planner@1.0.0

  Proceed? [Y/n] y

  Installing 15 skills...
  [1/15] incose-se-traceability@1.2.0 ... OK
  [2/15] prd-generator@1.0.0 ... OK
  ...
  [15/15] pipeline-orchestrator@1.0.0 ... OK

  Done! 15 skills installed to .cursor/skills/
```

#### US-353: 查看依赖关系树

```
作为 Skill 消费者，
我想要查看某个 Skill 的完整依赖关系树，
以便了解安装它会引入哪些其他 Skill。

验收标准：
- `skillhub deps <name>` 显示依赖树（树形缩进格式）
- `skillhub deps <name> --flat` 平铺列出所有依赖（去重）
- `skillhub deps <name> --reverse` 显示反向依赖（谁依赖了这个 Skill）
- Web 详情页展示可视化依赖关系图
- 标注哪些是必需依赖、哪些是可选依赖
```

#### US-354: 依赖感知的卸载（US-306 增强）

```
作为 Skill 消费者，
我想要卸载 Skill 时得到依赖影响提示，
以便避免误删被其他 Skill 依赖的组件。

本 US 是 US-306（基本卸载）的依赖管理增强，共享 `skillhub uninstall` 命令。

验收标准：
- `skillhub uninstall <name>` 检查是否有其他已安装 Skill 依赖它
- 有反向依赖时警告并列出受影响的 Skill
- 支持 --force 强制卸载（即使有反向依赖）
- 支持 --prune 同时卸载不再被任何 Skill 依赖的孤立依赖
```

#### US-355: 依赖冲突检测

```
作为平台管理员，
我想要系统自动检测依赖冲突，
以便避免版本不兼容导致 Skill 运行异常。

验收标准：
- 安装时检测版本冲突（A 要求 X>=2.0，B 要求 X<2.0）
- 冲突时输出详细的冲突路径和建议解决方案
- `skillhub check` 扫描已安装 Skill 的依赖一致性
- 发布时校验依赖版本范围是否合理（过宽/过窄警告）
```

### 5.5 核心功能 - Claude Code Marketplace 兼容

#### US-501: 生成 marketplace.json

```
作为平台管理员，
我想要 API 自动生成符合 Anthropic 官方 schema 的 marketplace.json，
以便 Claude Code 用户可以通过 /plugin marketplace add 直接订阅。

验收标准：
- GET /api/v1/marketplace.json 返回有效的 Anthropic marketplace.json
- 包含所有 published 状态的 Skill
- 每个 plugin entry 包含 name、source、description、version、author
- source 字段指向 SkillHub 下载端点
- marketplace name 使用 skillhub-<org-name> 格式
- JSON 结构通过 Anthropic plugin validate 校验
```

#### US-502: Claude Code 原生安装

```
作为 Claude Code 用户，
我想要通过 Claude Code 原生命令安装 SkillHub 上的 Skill，
以便不需要额外安装 CLI 工具。

验收标准：
- 用户执行 /plugin marketplace add <skillhub-url> 成功添加 SkillHub 为 marketplace
- 用户执行 /plugin install <skill-name>@skillhub 成功安装 Skill
- 安装后 Skill 出现在 Claude Code 的可用 Skill 列表中
```

### 5.6 核心功能 - 认证与权限

#### US-601: CLI 登录

```
作为 Skill 开发者，
我想要通过 CLI 安全登录 SkillHub，
以便发布 Skill 和访问私有内容。

验收标准：
- 执行 `skillhub login` 启动 Device Authorization Grant 流程
- 终端显示验证 URL 和用户码
- 用户在浏览器打开 URL 并在 Keycloak 登录授权
- CLI 轮询获取 access_token 后自动完成
- Token 安全存储到 OS keyring（macOS Keychain / Linux SecretService / Windows Credential Locker）；keyring 不可用时 fallback 到 ~/.skillhub/credentials.json（文件权限 600）
- 后续请求自动携带 Bearer Token
- Token 过期时自动用 refresh_token 续期
```

#### US-602: Web 登录

```
作为团队管理员，
我想要通过 Web 界面登录 SkillHub，
以便浏览统计数据和管理 Skill。

验收标准：
- Web 前端通过 Keycloak OIDC + PKCE 实现登录
- 登录后显示用户名、角色、团队信息
- 未登录用户可浏览公开 Skill 但不可下载和发布
- 支持登出操作
```

#### US-603: 基本 RBAC 权限

```
作为平台管理员，
我想要基于角色控制用户权限，
以便保证平台安全和合规。

验收标准：
- ADMIN 角色：全部权限（管理用户、Skill CRUD、查看所有统计）
- TEAM_LEAD 角色：发布和管理本团队 Skill、查看本团队统计
- DEVELOPER 角色：发布 Skill、下载、搜索、查看个人统计
- VIEWER 角色：搜索、浏览公开 Skill 元数据（不含下载）
- 未认证用户：仅可通过 Web 浏览公开 Skill 元数据（不可下载，引导登录）

注：Phase 1 仅实现单组织部署下的角色权限控制，不实现多组织 / 多团队隔离与 `public / team / private` 可见性控制；相关治理能力见 Phase 3。
```

### 5.7 核心功能 - 下载统计

#### US-701: 记录下载事件

```
作为平台管理员，
我想要记录每次 Skill 下载事件，
以便分析使用情况和趋势。

验收标准：
- 每次 CLI install 或 API download 调用记录一条 DownloadLog
- 记录字段：skill_id、version_id、user_id（必填，下载需认证）、agent_type（cursor/claude_code/cli/web）、时间戳
- Skill 表的 download_count 字段同步递增
- 所有下载均需认证并校验下载权限（Phase 1 为 DEVELOPER / TEAM_LEAD / ADMIN），确保 user_id 可追溯
```

#### US-702: 查看 Skill 下载统计

```
作为 Skill 开发者，
我想要查看自己发布的 Skill 被下载了多少次，
以便了解使用情况和价值。

验收标准：
- CLI: `skillhub info <name>` 显示总下载量
- Web: Skill 详情页展示下载趋势图（最近 30 天日下载量）
- 按版本分布展示下载量
- 按 Agent 类型（Cursor / Claude Code）分布展示
```

---

## 6. 成功指标

采用 HEART 框架定义核心指标：

### 6.1 North Star Metric

**月活跃安装次数 (Monthly Active Installs, MAI)** — 每月通过 CLI 或 Web 成功安装 Skill 的总次数。

| 阶段 | 目标 |
|------|------|
| Phase 1 发布后 1 个月 | MAI >= 50（种子用户验证） |
| Phase 2 发布后 3 个月 | MAI >= 500 |
| Phase 3 发布后 6 个月 | MAI >= 2,000 |

### 6.2 HEART 指标体系

| 维度 | 指标 | Phase 1 目标 | 度量方式 |
|------|------|:---:|------|
| **Happiness** | CLI 命令执行成功率 | >= 95% | 错误日志/总请求比 |
| **Engagement** | 每用户月均安装次数 | >= 3 | DownloadLog 统计 |
| **Adoption** | 注册用户中活跃发布者占比 | >= 10% | 至少发布过 1 个 Skill |
| **Retention** | 月活用户次月留存率 | >= 60% | 连续两月有安装行为 |
| **Task Success** | 搜索到安装的转化率 | >= 30% | 搜索 API -> 下载 API 漏斗 |

### 6.3 技术指标

| 指标 | 目标 |
|------|------|
| API 响应时间 (P95) | < 500ms |
| Skill 包下载速度 (10KB 包) | < 2s |
| CLI install 端到端耗时 | < 5s |
| 全文搜索响应时间 | < 200ms |
| 系统可用性 (月度) | >= 99.5% |

---

## 7. 范围定义

### 7.1 Phase 1 - MVP (In-Scope)

| 模块 | 功能 | 对应用户故事 |
|------|------|:---:|
| **后端 API** | Skill CRUD、版本管理、搜索、下载、统计记录 | US-101~103, 201, 701 |
| **后端 API** | Keycloak JWT 认证、基本 RBAC（不含多租户隔离） | US-601~603 |
| **后端 API** | marketplace.json 动态生成 | US-501 |
| **后端 API** | 依赖解析、依赖树查询、冲突检测 | US-351~355 |
| **CLI 工具** | install、publish、search、list、info、login、outdated 命令 | US-301~307 |
| **CLI 工具** | Cursor + Claude Code 双格式安装器 | US-301~303 |
| **CLI 工具** | 项目级 Agent 格式自动检测（.cursor/ / .claude/ 目录探测） | US-303 |
| **CLI 工具** | 级联安装依赖、依赖树查看、依赖感知卸载 | US-352~354 |
| **Web 前端** | Marketplace 首页（搜索 + 分类 + 卡片） | US-202 |
| **Web 前端** | Skill 详情页（README + 安装命令 + 统计 + 依赖关系图） | US-203, 353, 702 |
| **Web 前端** | Keycloak OIDC 登录 | US-602 |
| **基础设施** | Docker Compose 独立部署（PostgreSQL、Redis、MinIO、Keycloak） | - |
| **包格式** | 统一 skill.json + SKILL.md 规范（含 dependencies/optionalDependencies） | US-103, 351 |

### 7.2 Phase 2 - 社区功能 (Future)

- 评论和评分系统（1-5 星 + 文字评价）
- 用户主页（发布的 Skill、下载统计、获得的评价）
- 排行榜（下载量、评分、贡献排名）
- 标签管理和分类管理后台

### 7.3 Phase 3 - 企业治理 (Future)

- 多组织 / 多团队管理
- 发布审批工作流（提交 -> 评审 -> 批准/驳回）
- 完整的 RBAC 管理界面
- 审计日志
- Skill 可见性管控（public / team / private）

### 7.4 Phase 4 - 高级功能 (Future)

- Skill 自动化测试（CI 集成）
- AI 智能推荐（基于使用模式和项目上下文）
- Webhook 通知（新版本、评论、审批）
- 从 Git 仓库自动导入和同步
- Skill 使用效果反馈（打分 + 使用场景回馈）

### 7.5 Out of Scope

- Skill 在线编辑 / Web IDE
- **非 Markdown 组件分发**（Hook/MCP Server/LSP Server 等可执行文件）— Anthropic 官方和 PRPM 已支持，但涉及安全沙箱和执行权限，建议 Phase 4+ 评估
- **超过 2 个 Agent 平台的兼容**（如 Copilot、Windsurf、Gemini 等）— agent-skills-cli 支持 45 个，但企业场景聚焦 Cursor + Claude Code 即可
- 与 Anthropic 官方 Marketplace 的双向同步
- 计费和付费 Skill 功能
- 移动端 App
- 多语言国际化（Phase 1 仅中文 + 英文）
- 公共社区模式（SkillHub 定位企业私有，公共社区已有 PRPM 等覆盖）

---

## 8. 技术考量

### 8.1 系统架构

```
               ┌─────────────────────────────────────────────────┐
               │                    客户端层                      │
               │  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
               │  │ CLI Tool │  │ Web 前端  │  │Claude Code   │  │
               │  │ (Click)  │  │ (React)  │  │(/plugin add) │  │
               │  └────┬─────┘  └────┬─────┘  └──────┬───────┘  │
               └───────┼─────────────┼───────────────┼───────────┘
                       │             │               │
                       ▼             ▼               ▼
               ┌─────────────────────────────────────────────────┐
               │              FastAPI 后端 (:8100)                │
               │  ┌──────────────────────────────────────────┐   │
               │  │  /api/v1/skills     (CRUD + 搜索 + 下载)  │   │
               │  │  /api/v1/auth       (Keycloak OIDC)      │   │
               │  │  /api/v1/marketplace.json (Claude兼容)    │   │
               │  └──────────────────────────────────────────┘   │
               │  ┌──────────┐  ┌──────────┐  ┌──────────┐ ┌────────┐│
               │  │ Skill    │  │ Package  │  │ Compat   │ │Dep     ││
               │  │ Service  │  │ Service  │  │ Service  │ │Resolver││
               │  └────┬─────┘  └────┬─────┘  └────┬─────┘ └───┬───┘│
               └───────┼─────────────┼───────────────┼───────────┘
                       │             │               │
          ┌────────────┼─────────────┼───────────────┼────────────┐
          │            ▼             ▼               ▼            │
          │  ┌──────────────┐ ┌──────────┐ ┌──────────────────┐  │
          │  │ PostgreSQL   │ │  MinIO   │ │     Redis        │  │
          │  │ (元数据+FTS) │ │ (S3包)   │ │ (缓存+排行榜)    │  │
          │  │ :25432       │ │ :29000   │ │ :26379           │  │
          │  └──────────────┘ └──────────┘ └──────────────────┘  │
          │                                                      │
          │  ┌──────────────────────────────────────────────────┐ │
          │  │          Keycloak (:28080)                        │ │
          │  │  Realm: skillhub | OIDC + RBAC                   │ │
          │  └──────────────────────────────────────────────────┘ │
          │                    基础设施层 (Infra)                    │
          └──────────────────────────────────────────────────────┘
```

### 8.2 技术选型

| 层次 | 技术 | 版本 | 选型理由 |
|------|------|------|----------|
| **后端框架** | FastAPI | 0.115+ | 异步高性能，自动 OpenAPI 文档生成 |
| **ORM** | SQLAlchemy 2.0 (async) | 2.0+ | 成熟生态，原生支持 PostgreSQL 特性 |
| **数据库迁移** | Alembic | 1.13+ | SQLAlchemy 标配，自动生成迁移脚本 |
| **数据库** | PostgreSQL | 16 | 内置全文搜索（tsvector + GIN），JSONB 支持 |
| **缓存** | Redis | 7 | 排行榜（Sorted Set）、统计缓存、速率限制 |
| **对象存储** | MinIO | latest | S3 兼容 API，Skill 包存储 |
| **认证** | Keycloak | 24.0 | OIDC 标准，RBAC，Device Auth Grant |
| **JWT 验证** | python-jose[cryptography] + PyJWT | 3.3.0+ / latest | 与 Keycloak JWKS / JWT 校验生态兼容，支持 RS256 签名验证 |
| **CLI 框架** | Click + Rich | latest | Python 生态最佳 CLI 框架，Rich 美化输出 |
| **前端框架** | React 19 + Vite 6 | latest | 与 AMR 前端一致的技术栈 |
| **UI 组件** | Ant Design 5 | 5.x | 企业级组件库，与 AMR 前端一致 |
| **打包格式** | tar.gz + SHA256 | - | 简单可靠，跨平台兼容 |

### 8.3 数据模型

核心表：

| 表名 | 说明 | 关键字段 |
|------|------|----------|
| `users` | 用户表 | id, keycloak_sub, username, display_name, email, role |
| `skills` | Skill 元数据 | id, name(UK), display_name, description, category, visibility, author_id, download_count, avg_rating(Phase 2), status, search_vector(GIN) |
| `skill_versions` | 版本表 | id, skill_id(FK), version, changelog, s3_key, checksum_sha256, skill_meta(JSONB) |
| `skill_tags` | 标签关联 | skill_id(FK), tag(String) |
| `download_logs` | 下载事件 | id, skill_id(FK), version_id(FK), user_id(FK), agent_type, ip_hash, downloaded_at |
| `skill_dependencies` | 依赖关系 | id, version_id(FK), dependency_skill_name, version_range, is_optional, resolved_version_id(FK, nullable) |

依赖关系说明：
- 依赖声明绑定到**版本**级别（`skill_versions`），不同版本可以有不同依赖
- `version_range` 使用语义化版本范围表达式（`>=1.0.0`、`^1.2`、`~1.2.3`、`latest`）
- `is_optional` 标记可选依赖（如 `ux-audit-runner` 仅前端项目需要）
- `resolved_version_id` 由服务端在解析时填充，指向满足条件的最新版本

索引策略：
- `skills.name`: UNIQUE INDEX（精确查找 + CLI 安装）
- `skills.category`: BTREE INDEX（分类筛选）
- `skills.search_vector`: GIN INDEX（全文搜索）
- `download_logs.skill_id` + `downloaded_at`: 复合 INDEX（统计查询）
- `skill_dependencies.version_id`: BTREE INDEX（查找某版本的所有依赖）
- `skill_dependencies.dependency_skill_name`: BTREE INDEX（反向查找谁依赖了某 Skill）

### 8.4 Skill 包格式规范

```
<skill-name>.tar.gz
├── skill.json           # 必需 - 统一元数据
├── SKILL.md             # 必需 - Skill 指令内容（Cursor 兼容）
├── README.md            # 可选 - 说明文档（Web 详情页渲染）
└── references/          # 可选 - 辅助参考文档
    └── *.md
```

`skill.json` 完整 schema：

```json
{
  "name": "code-review-expert",
  "version": "1.2.0",
  "displayName": "代码评审专家",
  "description": "高级代码评审 Skill，支持 Java、TypeScript 多语言...",
  "author": {
    "name": "张三",
    "email": "zhangsan@example.com",
    "team": "平台组"
  },
  "category": "code-quality",
  "tags": ["review", "java", "typescript", "best-practices"],
  "compatibility": {
    "cursor": { "minVersion": "0.40" },
    "claudeCode": { "minVersion": "1.0" }
  },
  "dependencies": {
    "code-review-excellence": ">=1.0.0",
    "web-design-guidelines": "^1.2.0"
  },
  "optionalDependencies": {
    "ux-audit-runner": ">=1.0.0"
  },
  "license": "MIT",
  "repository": "https://github.com/org/skill-repo",
  "homepage": "https://skillhub.example.com/skills/code-review-expert"
}
```

**依赖版本范围语法**（兼容 npm semver 规范）：

| 表达式 | 含义 | 示例 |
|--------|------|------|
| `"1.2.0"` | 精确版本 | 只匹配 1.2.0 |
| `">=1.0.0"` | 最小版本 | 1.0.0 及以上 |
| `"^1.2.0"` | 兼容版本（保持主版本） | >=1.2.0 <2.0.0 |
| `"~1.2.0"` | 补丁版本（保持次版本） | >=1.2.0 <1.3.0 |
| `"latest"` | 最新发布版本 | 始终取最新 |
| `">=1.0.0 <3.0.0"` | 版本范围 | 1.x 或 2.x |

### 8.5 安全性

| 方面 | 措施 |
|------|------|
| **认证** | Keycloak OIDC，JWT RS256 签名验证 |
| **授权** | RBAC（ADMIN / TEAM_LEAD / DEVELOPER / VIEWER） |
| **传输** | 全链路 HTTPS（生产环境） |
| **存储** | MinIO 服务端加密（SSE-S3） |
| **包完整性** | SHA256 校验和（上传时计算，下载时验证） |
| **速率限制** | Redis 令牌桶（API 100 req/min/user, 下载 30 req/min/user） |
| **CORS** | 允许 Web 前端域名跨域访问 API（`Access-Control-Allow-Origin`），开发环境允许 `localhost:*` |
| **凭证存储** | CLI 使用 OS keyring（macOS Keychain / Linux SecretService / Windows Credential Locker）；fallback 到 `~/.skillhub/credentials.json`（文件权限 600） |

### 8.6 性能

| 操作 | 目标 | 实现方式 |
|------|------|----------|
| Skill 列表 | < 200ms | Redis 缓存热门列表，TTL 5min |
| 全文搜索 | < 200ms | PostgreSQL tsvector + GIN 索引 |
| 下载 Skill 包 | < 2s | MinIO 直连，Redis 缓存 presigned URL |
| 发布 Skill | < 5s | 异步校验 + MinIO 直传 |
| marketplace.json | < 500ms | Redis 缓存，Skill 变更时失效 |

### 8.7 兼容性与集成

**Cursor 兼容**：
- 安装到 `.cursor/skills/<name>/SKILL.md` + `references/`
- 与现有 `.cursor/skills/` 约定完全一致
- SKILL.md 格式保持 YAML front matter + Markdown 正文

**Claude Code 兼容**：
- 自动生成 `.claude-plugin/plugin.json` 符合 Anthropic 官方规范
- 动态生成 `marketplace.json` 可直接被 `/plugin marketplace add` 引用
- 支持 GitHub / Git URL / 相对路径三种 source 类型

### 8.8 架构决策记录（ADR）

> 详细 ADR 见 `docs/系统架构设计_SkillHub_v1.0.md` 第九章。本节仅保留 PRD 级摘要，避免与架构文档重复维护。

| ADR | 决策问题 | 当前选择 | 备选方案 | 状态 |
|-----|---------|---------|---------|:----:|
| ADR-001 | 后端框架选型 | FastAPI | Django REST, Flask | 已决定 |
| ADR-002 | 全文搜索方案 | PostgreSQL tsvector + GIN | Elasticsearch, MeiliSearch | 已决定 |
| ADR-003 | 排行榜实现 | Redis Sorted Set | 数据库聚合查询 | 已决定 |
| ADR-004 | 依赖解析位置 | 服务端解析（`/api/v1/skills/resolve`） | CLI 端本地解析 | 已决定 |
| ADR-005 | Skill 包格式 | tar.gz + SHA256 | zip, OCI artifact, npm tarball | 已决定 |
| ADR-006 | 部署形态 | Phase 1 模块化单体 | 直接微服务 | 已决定 |
| ADR-007 | Keycloak 部署策略 | 独立实例（28080） | 共享 AMR Keycloak Realm | 待评审 |

### 8.9 可观测性

| 方面 | Phase 1 方案 | 说明 |
|------|-------------|------|
| **日志** | 结构化 JSON 日志 (structlog) | 每条日志含 request_id、user_id、时间戳 |
| **指标** | FastAPI 内置 /metrics (Prometheus 格式) | 请求计数、延迟直方图、错误率 |
| **追踪** | request_id 透传（HTTP Header `X-Request-ID`） | Phase 2 引入 OpenTelemetry |
| **健康检查** | GET /health | 返回 DB/MinIO/Redis/Keycloak 连通性状态 |

### 8.10 API 版本策略

- Phase 1 所有端点使用 `/api/v1/` URL 路径版本
- 未来 v2 迁移策略：v1 和 v2 端点并行运行，v1 标记 Deprecated + Sunset Header，给予 6 个月过渡期
- CLI 客户端通过 `Accept: application/vnd.skillhub.v1+json` Header 指定版本（可选）

---

## 9. 设计与 UX 要求

### 9.1 设计原则

- **CLI 优先**：开发者的主要交互界面是终端，Web 是补充和展示
- **零配置上手**：`pip install skillhub-cli && skillhub search "review"` 即可使用
- **信息密度适当**：搜索结果表格紧凑有序，详情页信息分层展示
- **一致的视觉语言**：Web 前端使用 Ant Design 5，与 AMR 现有管理端风格一致

### 9.2 CLI UX 设计

```bash
# 搜索结果 - Rich 表格输出
$ skillhub search "code review"
  Showing 3 results for "code review"

  NAME                  VERSION  DOWNLOADS  DESCRIPTION
  code-review-expert    1.2.0    1,234      高级代码评审，支持多语言
  quick-review          0.9.0    567        快速代码审查助手
  pr-review-checklist   2.0.1    890        PR 评审检查清单

# 安装成功 - 彩色输出
$ skillhub install code-review-expert
  Installing code-review-expert@1.2.0...
  Downloaded 12.3 KB (SHA256: a1b2c3...)
  Installed to .cursor/skills/code-review-expert/
  Done! Skill is ready to use in Cursor.

# 发布成功
$ skillhub publish .
  Validating skill.json... OK
  Packaging SKILL.md + references/... OK
  Uploading code-review-expert@1.2.0 (12.3 KB)... OK
  Published! https://skillhub.example.com/skills/code-review-expert
```

### 9.3 Web 页面线框

**首页 Marketplace**：
- 顶部：Logo + 搜索栏（占据全宽的大搜索框）+ 登录按钮
- 统计条：Skill 总数 | 总下载量 | 贡献者数
- 主区域：3x4 Skill 卡片网格（名称、简介、下载数、标签）
- 左侧边栏：分类树（code-quality、devops、testing 等）

**Skill 详情页**：
- 左侧 70%：README 渲染 + 版本历史 Tabs
- 右侧 30%：安装命令框（一键复制）+ 下载趋势图 + 元数据列表
- 底部：兼容性标识（Cursor/Claude Code 图标 + 版本要求）

### 9.4 响应式设计

- Desktop (>= 1200px)：完整双栏布局
- Tablet (768-1199px)：卡片网格降为 2 列，侧边栏可折叠
- Mobile (< 768px)：单列布局，搜索栏全宽，分类筛选改为下拉选择

---

## 10. 时间线与里程碑

### Phase 1 MVP (4 周)

> **工期风险说明**：4 周交付 API + CLI + Web + 依赖引擎 + Auth + 基础设施偏激进。W1-W3 聚焦 P0 核心闭环（发布→搜索→安装），W4 为 P1 增强。如时间不够，Web 前端可延后至 W5，CLI 是核心交互渠道。

| 周次 | 里程碑 | 优先级 | 交付物 |
|:---:|--------|:---:|--------|
| **W1** | 项目脚手架 + 基础设施 | P0 | Git 仓库初始化、Docker Compose、Keycloak realm、数据模型（含 skill_dependencies 表）+ Alembic 迁移、健康检查端点 |
| **W2** | 后端 API + 依赖引擎 | P0 | Skill CRUD API、MinIO 存储、搜索、Keycloak JWT 集成、依赖解析器（DAG 拓扑排序 + semver 匹配 + 冲突检测）、依赖树 API |
| **W3** | CLI 核心 + 兼容层 | P0 | CLI install（级联依赖安装）/publish（依赖校验）/search/login/deps 命令、Cursor/Claude Code 双格式安装器、marketplace.json 生成 |
| **W4** | Web 前端 + 集成测试 | P1 | Marketplace 首页、Skill 详情页（含依赖关系图）、端到端验证（含依赖链安装）、README 文档 |

### Phase 2 社区功能 (2 周)

| 周次 | 里程碑 | 交付物 |
|:---:|--------|--------|
| **W5** | 评论评分 + 统计面板 | Review API、Rating 系统、下载趋势图、排行榜 |
| **W6** | 用户主页 + 标签管理 | 用户 Profile 页、分类/标签 CRUD、管理后台 |

### Phase 3 企业治理 (2 周)

| 周次 | 里程碑 | 交付物 |
|:---:|--------|--------|
| **W7** | 审批工作流 + 多租户 | PublishRequest 模型、审批 API、组织/团队管理 |
| **W8** | 管理后台 + 审计日志 | Admin 管理界面、操作审计、权限管理 UI |

---

## 11. 风险与缓解

| # | 风险 | 影响 | 可能性 | 缓解措施 |
|:---:|------|:---:|:---:|--------|
| R1 | Cursor/Claude Code 格式规范变更 | 高 | 中 | 兼容层抽象隔离，格式转换逻辑集中在 compat_service.py |
| R2 | 团队采纳率低 | 高 | 中 | 预埋示例 Skill（团队现有 8 个 Skill），CLI 零配置体验降低门槛 |
| R3 | MinIO 存储空间不足 | 中 | 低 | Skill 包通常 < 100KB，设置上传大小限制（1MB），定期清理旧版本 |
| R4 | PostgreSQL FTS 不满足中文搜索需求 | 中 | 中 | Phase 1 使用 `simple` 分词器 + LIKE 补充；后续可引入 jieba 分词或 Elasticsearch |
| R5 | Keycloak 配置复杂度 | 低 | 中 | 提供预配置 realm-export.json，Docker Compose 自动导入 |
| R6 | CLI 跨平台兼容性问题 | 中 | 低 | 使用纯 Python 实现，避免系统级依赖；CI 测试覆盖 macOS / Linux / Windows |

---

## 12. 依赖与假设

### 12.1 依赖

| 依赖 | 类型 | 说明 |
|------|------|------|
| Docker / Docker Compose | 基础设施 | 本地开发和生产部署均依赖 |
| Python 3.11+ | 运行环境 | 后端 API 和 CLI 工具 |
| Node.js 18+ / pnpm | 运行环境 | Web 前端构建 |
| Keycloak 24.0 | 认证服务 | 独立部署实例 |
| MinIO | 存储服务 | 或兼容 S3 API 的云存储 |

### 12.2 假设

| 假设 | 验证方式 |
|------|----------|
| 团队成员已在使用 Cursor 或 Claude Code | 调查现有工具使用情况 |
| 团队已有一定数量的 Skill 资产（>= 5 个） | 扫描现有 .cursor/skills/ 目录 |
| 开发者愿意使用 CLI 工具管理 Skill | MVP 后收集使用反馈 |
| Skill 包大小通常 < 100KB | 分析现有 Skill 文件大小 |
| 一个 Keycloak 实例可承载 100+ 用户 | Keycloak 性能基准测试 |

---

## 13. 开放问题

> 本节保留仍待决策的问题，并显式标注本轮已拍板事项；`Resolved` 项不再作为阻塞性问题。

| # | 问题 | 状态 | 影响范围 | 竞品参考 |
|:---:|------|:---:|--------|--------|
| Q1 | 是否需要支持从 Git 仓库直接导入 Skill（类似 skhub 的 GitHub import）？ | Open | Phase 1/2 scope | skhub, agent-skills-cli |
| Q2 | CLI 是否需要支持 proxy 配置（企业防火墙场景）？ | Open | CLI 设计 | - |
| Q3 | Skill 的可见性（public/team/private）在 Phase 1 是否需要实现？ | Resolved: No（Phase 3） | 权限模型 | - |
| Q4 | 是否需要支持 Skill 模板初始化（`skillhub init --template`）？ | Open | CLI UX | PRPM (`prpm init`) |
| Q5 | marketplace.json 的更新频率和缓存策略如何设定？ | Open | 性能 | Anthropic Official |
| Q6 | 下载统计是否需要排除 CI/CD 自动化的重复下载？ | Open | 统计准确性 | - |
| Q7 | 是否需要支持 Skillset/Collection 合集功能（一键安装团队标准工具集）？ | Open | Phase 2 scope | skhub, PRPM |
| Q8 | Phase 3+ 是否扩展支持 Hook/MCP Server 等非 Markdown 组件分发？ | Open | 架构设计 | Anthropic, PRPM |
| Q9 | 是否需要 `skillhub index` 扫描本地现有 Skill 并注册到平台？ | Open | 迁移体验 | PRPM (`prpm index`) |
| Q10 | 是否支持 `skillhub outdated` 过期检测命令？ | Resolved: Yes（US-307, Phase 1） | CLI 功能 | PRPM |

---

## 14. 附录

### 14.1 竞品深度对比分析

#### 14.1.1 平台定位与规模

| 平台 | 定位 | Skill 数量 | 支持 Agent 数 | 开源 | 运营模式 |
|------|------|:---:|:---:|:---:|------|
| **Anthropic Official** | 官方公共 | ~100 | 1 (Claude Code) | 部分开源 | Anthropic 维护 |
| **Agent Skills Hub (skhub)** | 开源公共 | 3,451+ | 2 (Claude/Cursor) | Y | 社区驱动 |
| **PRPM** | 公共商业 | 7,500+ | 13+ | N | 商业运营 |
| **agent-skills-cli** | 公共聚合 | 175,000+ | 45+ | Y | 开源聚合 |
| **ClaudeSkills.co** | 公共 Web | 200+ | 2 | N | Web 展示 |
| **SkillHub (本项目)** | **企业私有** | **自建** | **2 (Cursor+Claude)** | **私有** | **企业自运营** |

#### 14.1.2 支持的包格式与内容类型

这是一个关键差异点。各平台支持的内容类型远不止 Markdown Skill：

| 内容类型 | Anthropic Official | skhub | PRPM | agent-skills-cli | SkillHub (当前) | 说明 |
|----------|:---:|:---:|:---:|:---:|:---:|------|
| **Skill (SKILL.md)** | Y | Y | Y | Y | **Y** | 核心 — 教 Agent 做事的指令文档 |
| **Agent (子代理)** | Y | N | Y | N | **N** | 专门化子代理，可执行多步任务 |
| **Slash Command** | Y | N | Y | N | **N** | 用户触发的命令快捷方式 |
| **Rule (规则)** | N | N | Y | Y | **N** | IDE 规则/编码标准（.cursorrules 等） |
| **Hook (钩子)** | Y | N | Y | N | **N** | 事件驱动的 Shell 脚本（非 Markdown） |
| **MCP Server** | Y | N | Y | N | **N** | 外部工具连接器（非 Markdown） |
| **LSP Server** | Y | N | N | N | **N** | 语言服务器集成（二进制） |
| **Workflow** | N | N | Y | N | **N** | 多步自动化流程 |
| **Template** | N | N | Y | N | **N** | 项目模板/脚手架 |
| **Plugin (捆绑包)** | Y | N | Y | N | **N** | 多组件的复合包 |
| **Collection (合集)** | N | Y | Y | N | **N** | 多个 Skill 的策划集合 |

**关键发现：** SkillHub 当前仅支持 Skill（SKILL.md），而 Anthropic 官方和 PRPM 支持 5 种以上组件类型（包括非 Markdown 的 Hooks、MCP Server、LSP Server）。

#### 14.1.3 功能维度全面对比

| 功能 | Anthropic Official | skhub | PRPM | agent-skills-cli | SkillHub (计划) |
|------|:---:|:---:|:---:|:---:|:---:|
| **分发** | | | | | |
| CLI 安装 | /plugin install | skhub add | prpm install | skills install | skillhub install |
| Web 浏览 | N | Y | Y | N | **Y** |
| Git 仓库导入 | Y (source) | Y (GitHub) | N | Y (Git/npm) | **N (Q1)** |
| npm 包分发 | Y (npm source) | N | Y (npm) | Y (npm) | **N** |
| 格式转换安装 | N | N | **Y (--as)** | **Y (-a)** | 双格式兼容 |
| 私有仓库支持 | Y (token) | N | **Y (registry)** | **Y (.skillsrc)** | **Y (Keycloak)** |
| **版本管理** | | | | | |
| 语义版本 | Y | N | **Y** | N | **Y** |
| 版本锁定 | Y (sha pin) | N | **Y (lock file)** | **Y (lock)** | **Phase 2** |
| 更新检测 | Y (auto) | Y (refresh) | **Y (outdated)** | Y (update) | **Y** |
| Release Channel | **Y (stable/latest)** | N | **Y (--tag beta)** | N | **N** |
| **搜索与发现** | | | | | |
| 关键词搜索 | /plugin discover | skhub search | prpm search | skills search | skillhub search |
| 分类浏览 | N | N | **Y (collections)** | N | **Y** |
| 标签筛选 | Y (keywords) | N | **Y (tags)** | N | **Y** |
| 趋势/排行 | N | N | **Y (trending)** | N | **Phase 2** |
| **质量与反馈** | | | | | |
| 下载统计 | N | N | **Y** | N | **Y** |
| 用户评分 | N | N | N | N | **Phase 2** |
| 评论系统 | N | N | N | N | **Phase 2** |
| 安全审查 | N | **Y (安全评估)** | N | N | **Phase 3** |
| 验证作者 | N | N | **Y** | N | **Phase 3** |
| **企业功能** | | | | | |
| 私有部署 | N | N | **Y (registry)** | **Y (.skillsrc)** | **Y** |
| 多租户 | N | N | N | N | **Phase 3** |
| RBAC 权限 | **Y (strict)** | N | N | N | **Y** |
| 审批工作流 | N | N | N | N | **Phase 3** |
| 审计日志 | N | N | N | N | **Phase 3** |
| SSO 集成 | N | N | N | N | **Y (Keycloak)** |
| **多平台支持** | | | | | |
| Cursor | N | Y | **Y** | **Y** | **Y** |
| Claude Code | **Y** | Y | **Y** | **Y** | **Y** |
| GitHub Copilot | N | N | **Y** | **Y** | N |
| Windsurf | N | N | **Y** | **Y** | N |
| Gemini CLI | N | N | **Y** | **Y** | N |
| 其他 Agent | N | N | **13+ 总计** | **45+ 总计** | 2 |

#### 14.1.4 各平台独有亮点

**Anthropic Official Marketplace**
- `marketplace.json` schema 是事实标准，Claude Code 原生支持
- `strict` 模式控制 plugin.json 是否为权威组件定义
- `extraKnownMarketplaces` 可预配置团队默认 marketplace
- `strictKnownMarketplaces` 管理员可锁定允许的 marketplace 来源
- `CLAUDE_CODE_PLUGIN_SEED_DIR` 支持容器/CI 预植入插件

**PRPM**
- `prpm install @user/pkg --as cursor` 跨格式转换安装（如 Claude 格式转 Cursor 格式）
- `prpm trending` 趋势发现
- `prpm collections` 策划合集
- `prpm schema --validate` 发布前校验
- `prpm publish --tag beta` 预发布标签
- 支持私有 registry（`prpm config set registry`）
- `prpm index` 扫描项目现有 prompt 文件自动注册

**agent-skills-cli**
- 45 个 Agent 平台支持（业内最广）
- `skills install @pkg -a claude,cursor` 同时安装到多平台
- `skills install @pkg --all` 安装到所有 45 个平台
- `.skillsrc` 配置私有 Git/npm source
- `skills export -t cursor,claude,copilot` 导出到多平台
- `skills install -s 'python-*'` glob 模式批量安装
- `skills install owner/repo#dev` 分支定位

**Agent Skills Hub (skhub)**
- 安全优先评估（审查权限模式、命令执行面、依赖卫生）
- Skillset 集合（`skhub add --skillset @team/devops-toolkit`）
- GitHub 一键导入（公共仓库的 SKILL.md 直接变成 published skill）
- `skills.json` 本地追踪已安装 Skill

#### 14.1.5 借鉴建议与 SkillHub 演进路线

基于竞品分析，以下功能建议纳入 SkillHub 的优先级评估：

**强烈建议借鉴 (Phase 1 或 Phase 2)**

| 功能 | 来源平台 | 建议阶段 | 理由 |
|------|----------|:---:|------|
| **Git 仓库导入** | skhub, agent-skills-cli | Phase 2 | `skillhub import https://github.com/org/repo` 直接从已有仓库导入 SKILL.md，降低迁移门槛 |
| **Skillset 合集** | skhub, PRPM | Phase 2 | 团队可创建标准工具集（如 `@platform/java-stack`），新成员一键安装 |
| **`skillhub init` 脚手架** | PRPM | Phase 1 | `skillhub init --template code-review` 快速创建标准 Skill 目录结构 |
| **`skillhub outdated` 过期检测** | PRPM | Phase 1 | 一目了然哪些已安装 Skill 有新版本 |
| **本地索引扫描** | PRPM | Phase 2 | `skillhub index` 扫描 .cursor/skills/ 自动发现并注册到平台 |

**建议考虑 (Phase 3+)**

| 功能 | 来源平台 | 建议阶段 | 理由 |
|------|----------|:---:|------|
| **跨格式转换** | PRPM, agent-skills-cli | Phase 3 | `skillhub install pkg --as cursor` 支持更灵活的格式输出 |
| **Plugin 复合包** | Anthropic Official | Phase 3 | 支持 Skill + Hook + MCP Server 的捆绑分发，而不仅仅是 SKILL.md |
| **Release Channel** | Anthropic Official | Phase 3 | stable/beta/canary 多通道分发 |
| **多 Agent 扩展** | agent-skills-cli | Phase 4 | 根据采纳情况考虑支持 Copilot、Windsurf 等更多 Agent |
| **安全审查评估** | skhub | Phase 3 | 对 Skill 内容进行权限模式和命令执行面审查 |

**暂不建议 (保持差异化)**

| 功能 | 理由 |
|------|------|
| 支持 45 个 Agent | 企业场景聚焦 Cursor + Claude Code 即可，过度兼容增加维护成本 |
| Hook / LSP Server 分发 | 非 Markdown 组件涉及安全审查和沙箱执行，复杂度高，建议作为 Phase 4+ 探索 |
| 公共社区模式 | SkillHub 定位企业私有，公共社区已有 PRPM 和 agent-skills-cli 覆盖 |

#### 14.1.6 SkillHub 差异化优势

相较于所有现有平台，SkillHub 的独有价值：

| 差异化点 | SkillHub | 竞品现状 |
|----------|----------|----------|
| **企业级 SSO** | Keycloak OIDC 集成 | 无一平台提供企业级 SSO |
| **RBAC 权限分层** | Admin/TeamLead/Developer/Viewer 四级 | 仅 Anthropic 有基本 strict 模式 |
| **审批工作流** | 发布需团队负责人审批 | 所有平台均为直接发布 |
| **多租户隔离** | 组织/团队级可见性控制 | 仅 public 或无 |
| **下载统计面板** | 趋势图 + Agent 分布 + 版本分布 | 仅 PRPM 有基础下载计数 |
| **评论评分系统** | 结构化评价 + 有用标记 | 无一平台提供 |
| **完全私有部署** | Docker Compose 一键部署 | PRPM 仅私有 registry，无完整私有部署 |

### 14.2 Skill 格式对照

| 格式要素 | Cursor | Claude Code (Plugin) | PRPM | agent-skills-cli | SkillHub (统一) |
|----------|--------|---------------------|------|-------------------|-----------------|
| 入口文件 | SKILL.md | SKILL.md | 多种 (.mdc/.md) | SKILL.md | SKILL.md |
| 元数据 | YAML front matter | plugin.json | prpm.json | YAML front matter | skill.json |
| 目录结构 | .cursor/skills/\<name\>/ | .claude-plugin/skills/\<name\>/ | 按格式/子类型 | .{agent}/skills/ | tar.gz 包 |
| 分发方式 | 文件复制 | marketplace.json + Git | CLI + registry | CLI + Git/npm | CLI + API |
| 版本管理 | 无 | plugin.json version | semver + lock | 无显式 | semver in skill.json |
| 依赖声明 | N (文本描述) | plugin.json dependencies | prpm.json dependencies | N | **skill.json dependencies + optionalDependencies** |
| 级联安装 | N | 部分 (marketplace 级) | Y (--deps) | N | **Y (自动解析 + 确认)** |
| 非 Markdown 支持 | N | Y (Hook/MCP/LSP) | Y (Hook/MCP/Tool) | N (仅 SKILL.md) | **N (Phase 1)** |
| 格式转换 | N | N | Y (--as) | Y (-a) | 双格式兼容 |

### 14.3 API 端点汇总

| 方法 | 路径 | 认证 | 说明 |
|------|------|:---:|------|
| GET | /health | N | 健康检查（返回 DB/MinIO/Redis 连通性，用于 Docker/K8s 就绪探针） |
| POST | /api/v1/auth/token | N | Keycloak 登录换取 token |
| GET | /api/v1/auth/me | Y | 当前用户信息 |
| GET | /api/v1/skills | N | Skill 列表（分页、筛选、排序） |
| GET | /api/v1/skills/{name} | N | Skill 详情 |
| POST | /api/v1/skills | Y | 创建 Skill（上传包） |
| POST | /api/v1/skills/{name}/versions | Y | 发布新版本 |
| GET | /api/v1/skills/{name}/versions/{ver}/download | Y | 下载 Skill 包（需认证，DEVELOPER / TEAM_LEAD / ADMIN） |
| GET | /api/v1/skills/{name}/stats | N | Skill 下载统计 |
| GET | /api/v1/skills/{name}/versions/{ver}/dependencies | N | 查看某版本的依赖列表 |
| GET | /api/v1/skills/{name}/dependencies/tree | N | 完整依赖树（递归展开） |
| GET | /api/v1/skills/{name}/dependents | N | 反向依赖（谁依赖了此 Skill） |
| POST | /api/v1/skills/resolve | Y | 批量解析依赖（返回带版本的安装计划） |
| GET | /api/v1/marketplace.json | N | Claude Code 兼容 marketplace |
| GET | /api/v1/categories | N | 分类列表 |
| GET | /api/v1/tags | N | 标签列表 |

---

## PRD 自检清单

- [x] **问题清晰**：Skill 碎片化管理、跨 Agent 兼容性差、分发效率低
- [x] **用户明确**：开发者（发布/安装）、团队管理员（统计/管控）、平台管理员（运维）
- [x] **成功可衡量**：MAI、安装成功率、搜索转化率、留存率
- [x] **范围有边界**：Phase 1~4 分层，Out of Scope 明确
- [x] **需求可测试**：每个 User Story 有明确的验收标准
- [x] **时间线现实**：Phase 1 MVP 4 周，范围适当
- [x] **风险已识别**：6 项风险 + 缓解措施
- [x] **利益相关者对齐**：待评审确认
