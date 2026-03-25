# SkillHub 用户使用手册

> **版本**: v1.3（内容修订） | **更新日期**: 2026-03-24 | **适用版本**: SkillHub CLI 0.1.4+ / Web

> **抽样验证**（仓库内 CLI + 线上注册中心 `http://8.136.122.123`）：`--version` / `health` / `search` / `info` / `info --versions` / `list` / `init`（三种模板）已跑通；`config discover` 依赖服务端已实现 `GET /api/v1/public/cli-config`（当前线上若仍为 404，请用手写 `~/.skillhub/config.toml` 或环境变量）；`publish --dry-run` 在**未补全** `skill.json` 的 `description`/`author` 时会失败（见 §6.5）。

---

## 0. 命令怎么敲（先看这一段）

本手册正文统一写 **`skillhub …`**。在你电脑上请按下表选用等价写法（**效果相同**）：

| 场景 | 推荐写法 |
|------|----------|
| 已安装 CLI，且终端能识别命令 | `skillhub …` 或 `skillhub_cli …`（`pip install` 后两者都会安装） |
| 提示找不到 `skillhub` / 未把 Scripts 加入 PATH（**Windows 常见**） | `python -m skillhub_cli …` 或 `py -3 -m skillhub_cli …` |
| 只有 `python3`、没有 `python`（**macOS 自带 Python 常见**） | `python3 -m skillhub_cli …` |
| 安装包本身 | `pip install skillhub-cli …` / `pip3 install …` / `python3 -m pip install …` |

下文不再逐条重复；你只要把示例里的 **`skillhub` 换成上表中适合你的那一套前缀** 即可。

---

## 目录

- [0. 命令怎么敲（先看这一段）](#0-命令怎么敲先看这一段)
- [1. SkillHub 是什么](#1-skillhub-是什么)
- [2. 快速开始](#2-快速开始)
- [3. 发现与搜索 Skill](#3-发现与搜索-skill)
  - [3.1 在 Web Marketplace 浏览](#31-在-web-marketplace-浏览)
  - [3.2 用 CLI 搜索](#32-用-cli-搜索)
  - [3.3 查看 Skill 详情](#33-查看-skill-详情)
- [4. 安装与管理 Skill](#4-安装与管理-skill)
  - [4.1 安装 Skill 到 Cursor 项目](#41-安装-skill-到-cursor-项目)
  - [4.2 安装 Skill 到 Claude Code 项目](#42-安装-skill-到-claude-code-项目)
  - [4.3 自动检测项目类型](#43-自动检测项目类型)
  - [4.4 查看已安装的 Skill](#44-查看已安装的-skill)
  - [4.5 更新 Skill](#45-更新-skill)
  - [4.6 检查过期 Skill](#46-检查过期-skill)
  - [4.7 卸载 Skill](#47-卸载-skill)
- [5. 依赖管理](#5-依赖管理)
  - [5.1 理解 Skill 依赖](#51-理解-skill-依赖)
  - [5.2 级联安装](#52-级联安装)
  - [5.3 查看依赖树](#53-查看依赖树)
  - [5.4 检查依赖健康](#54-检查依赖健康)
- [6. 创建与发布 Skill](#6-创建与发布-skill)
  - [6.1 登录 SkillHub](#61-登录-skillhub)
  - [6.2 初始化 Skill 项目](#62-初始化-skill-项目)
  - [6.3 编写 skill.json](#63-编写-skilljson)
  - [6.4 编写 SKILL.md](#64-编写-skillmd)
  - [6.5 发布到注册中心](#65-发布到注册中心)
  - [6.6 发布新版本](#66-发布新版本)
- [7. Web 功能指南](#7-web-功能指南)
  - [7.1 登录与个人仪表盘](#71-登录与个人仪表盘)
  - [7.2 下载统计面板](#72-下载统计面板)
  - [7.3 Claude Code 集成指南页](#73-claude-code-集成指南页)
- [8. Claude Code 用户专区](#8-claude-code-用户专区)
- [9. CLI 命令速查表](#9-cli-命令速查表)
- [10. 常见问题](#10-常见问题)

> 若目录链接在部分预览器中无法跳转，请用编辑器大纲或全文搜索章节标题。

---

## 1. SkillHub 是什么

SkillHub 是面向 AI 编程助手（Cursor、Claude Code）的 **Skill 注册中心与包管理平台**。

开发者将自己编写的 AI 工作流（Skill）发布到 SkillHub，其他人通过一条命令即可安装到自己的项目中，所有依赖自动处理。

SkillHub 为你解决三个核心问题：

- **发现**：通过 Web Marketplace 或 CLI 搜索，找到高质量的 AI Skill
- **安装**：一条命令安装 Skill 及其全部依赖，自动适配 Cursor 或 Claude Code 的目录结构
- **分享**：将你的 Skill 发布到注册中心，让团队或社区复用

---

## 2. 快速开始

### 前提条件

需要 **Python 3.9+**。在终端中任选一条能成功的命令查看版本：

```bash
python3 --version
# 或（Windows 上常见）
python --version
# 或
py -3 --version
```

- **macOS**：系统常只有 `python3`，没有 `python`；可用 `alias python=python3` 写入 `~/.zshrc` 后 `source ~/.zshrc`。
- **Windows**：优先试 `python` 或 `py -3`；安装后若找不到 `pip`，用 `python -m pip` / `py -3 -m pip`。

### 第一步：安装 CLI

在终端中执行（按你本机习惯把 `pip` 换成 `pip3` 或 `python3 -m pip` 即可）：

```bash
pip install skillhub-cli -i http://8.136.122.123:8099/simple/ --trusted-host 8.136.122.123
```

安装完成后验证（若 `skillhub` 不可用，见上文 [§0](#0-命令怎么敲先看这一段)）：

```bash
skillhub --version
skillhub health
```

> **找不到 `skillhub` 命令时**：用 `python3 -m skillhub_cli`（macOS 常见）或 `python -m skillhub_cli` / `py -3 -m skillhub_cli`（Windows）替代，子命令不变，例如 `python3 -m skillhub_cli health`。

### 第二步：注册中心地址（推荐用「发现」而不是手填）

**设计说明**：CLI **无法**猜出你部署在哪台机器；「本机地址」也不是通用解（开发机、跳板机、域名与内网 IP 都不一致）。合理做法是：**你只输入浏览器里能打开的 API 站点根地址**，由**后端**返回当前环境应对外暴露的 `registry_url` 与 `keycloak_url`，再写入本机配置。

- **配置文件路径**（各系统相同）：`~/.skillhub/config.toml`

**1）连公网/内网已部署的 SkillHub（推荐）** — 把下面示例里的地址换成你实际打开 Marketplace 的 **协议 + 主机（+ 端口）**，**不要**带 `/api/v1`：

```bash
skillhub config discover http://8.136.122.123
skillhub config show   # 确认已写入
```

等价于请求：`GET <你填的根地址>/api/v1/public/cli-config`，把返回结果写入 `config.toml`。

> **部署提示**：若执行 `discover` 后出现 **HTTP 404**，说明当前线上 API **尚未升级到**带该端点的版本。请暂时用手写 `~/.skillhub/config.toml` 或设置 `SKILLHUB_REGISTRY_URL` / `SKILLHUB_KEYCLOAK_URL`（与 §2 表格一致）；待服务端更新后再用 `discover`。

**2）本地开发** — 若 API 与 Keycloak 按仓库默认端口跑在本机，可跳过 `discover`：首次运行任意子命令时会生成配置，默认一般为 `registry_url = http://127.0.0.1:8000`、`keycloak_url = http://127.0.0.1:28080`（见 `skillhub_cli/defaults.py`，随版本可能调整）。

**3）仍要手动改时**（任选一种）：

| 方式 | 说明 |
|------|------|
| 改配置文件 | 编辑 `~/.skillhub/config.toml` 中的 `[registry].url` 与 `[auth].keycloak_url` |
| 环境变量覆盖 | `SKILLHUB_REGISTRY_URL`、`SKILLHUB_KEYCLOAK_URL`（优先级**高于**配置文件） |

**运维侧（反代 / 域名）**：若 API 在网关后面，请在服务端环境变量中设置 `SKILLHUB_PUBLIC_API_BASE_URL`、`SKILLHUB_PUBLIC_KEYCLOAK_URL`，以便 `public/cli-config` 对客户端返回**公网可达**的 URL（否则可能拿到内网或容器 hostname）。

**临时覆盖（当前终端会话，macOS / Linux）：**

```bash
export SKILLHUB_REGISTRY_URL=https://你的注册中心
```

**Windows（持久）：** `setx SKILLHUB_REGISTRY_URL https://你的注册中心`（需重开终端）；当前会话可用 cmd `set` 或 PowerShell `$env:...`。

### 第三步：试一下

```bash
skillhub search ""
```

看到 Skill 列表就说明一切就绪了。

---

## 3. 发现与搜索 Skill

### 3.1 在 Web Marketplace 浏览

打开浏览器访问 http://8.136.122.123 ，Marketplace 首页展示所有已发布的 Skill，你可以：

- **搜索**：顶部搜索栏支持按名称、标签或关键词实时搜索，输入即出结果
- **分类筛选**：左侧分类栏提供 CODE QUALITY、DEVOPS & CI/CD、ARCHITECTURE、TESTING、DOCUMENTATION 等快捷筛选
- **排序**：按下载量（DOWNLOADS）、更新时间（UPDATED）或名称（NAME）排序
- **浏览卡片**：每张 Skill 卡片展示名称、版本、描述、标签和下载量，点击进入详情页

### 3.2 用 CLI 搜索

```bash
# 搜索所有 Skill
skillhub search ""

# 按关键词搜索
skillhub search "code review"

# 按标签筛选（query 仍必填；搜全部则传空字符串）
skillhub search "" --tags testing

# 按下载量排序
skillhub search "" --sort downloads

# 翻页（每页 20 条；标题会显示「第 x/y 页，本页 n 条，共 m 条」）
skillhub search "" --page 2
```

搜索结果以表格形式展示 NAME、VERSION、DOWNLOADS、DESCRIPTION。列表为**分页结果**，`total` 表示命中总数，不等同于当前表格行数。

### 3.3 查看 Skill 详情

**CLI 方式：**

```bash
skillhub info pipeline-orchestrator
```

显示 Skill 的摘要（版本、描述、下载量、依赖列表等）。

```bash
skillhub info pipeline-orchestrator --versions
```

以表格列出该 Skill 在注册中心的**历史版本**（数据来自详情接口中的 `versions` 字段）。

**Web 方式：**

在 Marketplace 中点击任意 Skill 卡片进入详情页，页面包含：

- **README**：Skill 的设计思想和使用说明
- **VERSIONS**：版本历史列表，可切换查看不同版本
- **DEPENDENCIES**：依赖列表和可视化依赖树（支持展开/折叠，依赖名可点击跳转）
- **安装面板**：展开 "Install CLI" 查看 CLI 安装命令，并一键复制 Skill 安装命令
- **下载趋势**：最近 30 天的下载量趋势图
- **元信息**：命名空间、最新版本、发布时间、包大小
- **手动下载 .tar.gz**：仅包含**当前 Skill、当前版本**的包体，**不会**自动附带依赖 Skill；需要依赖时请用本手册 [§5](#5-依赖管理) 的 **CLI 安装**（默认级联安装），或自行按依赖列表逐个安装。

---

## 4. 安装与管理 Skill

### 4.1 安装 Skill 到 Cursor 项目

在你的项目根目录中执行：

```bash
skillhub install code-reviewer
```

CLI 会自动将 Skill 下载并安装到 `.cursor/skills/code-reviewer/` 目录，Cursor 即可识别和使用。

**指定版本安装：**

```bash
skillhub install code-reviewer@1.4.0
```

> 版本号须已在注册中心存在；可用 `skillhub info code-reviewer --versions` 查看历史版本后再指定。

### 4.2 安装 Skill 到 Claude Code 项目

```bash
skillhub install code-reviewer --agent claude-code
```

Skill 会被安装到 Claude Code 的插件目录中。

### 4.3 自动检测项目类型

在大多数情况下，你不需要手动指定 `--agent` 参数。CLI 会自动检测当前项目类型：

| 项目中存在 | 判定为 | 安装位置 |
|-----------|--------|---------|
| `.cursor/` 目录 | Cursor 项目 | `.cursor/skills/<name>/` |
| `.claude/` 目录或 `CLAUDE.md` | Claude Code 项目 | `.claude/plugins/<name>/` |
| 两者都存在 | 交互式提示选择 | 取决于用户选择 |
| 都不存在 | 默认 Cursor | 自动创建 `.cursor/skills/` |

### 4.4 查看已安装的 Skill

```bash
skillhub list
```

列出当前项目中已安装的所有 Skill，显示名称、版本和安装时间。

### 4.5 更新 Skill

```bash
# 更新指定 Skill 到最新版本
skillhub update code-reviewer

# 更新所有已安装的 Skill
skillhub update

# 跳过确认直接更新
skillhub update --yes
```

更新前会显示当前版本和新版本的对比以及变更日志。

### 4.6 检查过期 Skill

```bash
skillhub outdated
```

列出所有有新版本可用的已安装 Skill：

```
Skill          Current   Latest    Update Type
base-lib       1.0.0     1.2.0     Minor
core-utils     2.1.0     3.0.0     Major
```

如果所有 Skill 都是最新版本，输出 `All skills are up to date`。

### 4.7 卸载 Skill

```bash
# 卸载指定 Skill
skillhub uninstall code-reviewer

# 跳过确认
skillhub uninstall code-reviewer --yes
```

如果其他已安装的 Skill 依赖它，CLI 会发出警告并列出受影响的 Skill。

---

## 5. 依赖管理

### 5.1 理解 Skill 依赖

许多 Skill 之间存在依赖关系。例如 `pipeline-orchestrator` 会依赖多个子 Skill（具体数量以详情页 **DEPENDENCIES**、未安装前可用 `skillhub info <name>` 的依赖摘要为准）。**通过 CLI 执行 `skillhub install`（且未加 `--skip-deps`）时**，SkillHub 会解析并安装整条依赖链；**仅下载 Marketplace 上的单个 .tar.gz 不会自动带上这些依赖**。

依赖在 `skill.json` 中声明，支持两种类型：

- **dependencies**：必需依赖，安装时自动拉取
- **optionalDependencies**：可选依赖，默认不安装

版本约束支持以下格式：

| 格式 | 含义 | 示例 |
|------|------|------|
| `^1.2.3` | 兼容更新（major 不变） | 匹配 1.2.3 ~ 1.x.x |
| `~1.2.3` | 补丁更新（minor 不变） | 匹配 1.2.3 ~ 1.2.x |
| `>=1.0.0` | 大于等于 | 匹配 1.0.0 及以上 |
| `1.2.3` | 精确匹配 | 仅匹配 1.2.3 |

### 5.2 级联安装

安装一个带依赖的 Skill 时，CLI 会自动解析并安装完整的依赖链：

```bash
$ skillhub install pipeline-orchestrator

  Resolving dependencies...

  pipeline-orchestrator@1.4.0
  ├── incose-se-traceability@1.2.0
  ├── se-workflow-master@1.1.0
  ├── tech-architecture-review@1.0.0
  └── ... (14 dependencies total)

  14 dependencies will be installed (total 156 KB)
  Proceed? [Y/n] y

  ✓ Installed 15 package(s)
```

以上为示意；不同 Skill 依赖数量与确认文案以实际 CLI 输出为准。无人值守场景可加 **`--yes`** 跳过交互确认。

**控制依赖行为：**

```bash
# 跳过依赖，只安装 Skill 本身
skillhub install pipeline-orchestrator --skip-deps

# 自动确认，不询问
skillhub install pipeline-orchestrator --yes
```

### 5.3 查看依赖信息

**未安装到当前项目时**（只看注册中心里的声明）：

- **Web**：详情页 **DEPENDENCIES** 标签 — 可视化依赖树，支持展开/折叠。
- **CLI**：`skillhub info <name>` — 面板中会列出该 Skill 在元数据中的依赖名称（扁平列表）。

**已安装到当前项目后**（基于本机 `.installed.json` 的安装关系）：

```bash
# 以已安装的 Skill 名为准，查看安装树（未安装会报错）
skillhub deps <已安装的 name>
```

可选：`--flat` 扁平列表，`--reverse` 查看「谁依赖了我」。

示意输出：

```
my-skill
  dep-a
  dep-b
    dep-c
```

Web 详情页的依赖树与 CLI `deps` 的数据来源不同：前者来自注册中心版本元数据，后者来自**当前项目**已安装记录。

### 5.4 检查依赖健康

```bash
skillhub check
```

扫描当前项目中已安装的 Skill，检查：

- 是否有缺失的依赖
- 是否有版本冲突
- 是否有损坏的安装

---

## 6. 创建与发布 Skill

### 6.1 登录 SkillHub

发布 Skill 需要先登录：

```bash
skillhub login
```

CLI 会显示一个验证码和网址。在浏览器中打开该网址，输入验证码并完成登录授权，CLI 会自动完成后续步骤。

**查看当前身份：**

```bash
skillhub whoami
```

**登出：**

```bash
skillhub logout
```

### 6.2 初始化 Skill 项目

```bash
skillhub init my-awesome-skill
```

在当前目录创建 `my-awesome-skill/` 骨架：

```
my-awesome-skill/
├── SKILL.md          # 核心指令文件（AI Agent 实际读取和执行的内容）
├── skill.json        # 元数据清单（名称、版本、依赖等）
└── README.md         # 说明文档（Marketplace 详情页渲染）
```

支持三种模板（`--template` 可简写 `-t`；默认 **`basic`**，与省略 `-t` 等价）：

```bash
skillhub init my-skill                         # 基础 Skill（basic）
skillhub init my-skill -t with-deps            # 带依赖声明示例
skillhub init my-skill -t orchestrator         # 多 Agent 编排型
```

`init` 生成的 `skill.json` 中 **`description`、`author` 初始为空**，发布前必须按 §6.3 补全，否则 `skillhub publish --dry-run` 会校验失败。

### 6.3 编写 skill.json

`skill.json` 定义了 Skill 的元数据，CLI 在发布时会校验此文件。

**最简版（仅必填字段）：**

```json
{
  "name": "my-skill",
  "version": "0.1.0",
  "description": "My first skill",
  "author": "your-name"
}
```

**完整版（含可选字段）：**

```json
{
  "name": "my-awesome-skill",
  "version": "1.0.0",
  "description": "帮助开发者自动生成单元测试的 Skill",
  "author": "your-name",
  "agent_types": ["cursor"],
  "dependencies": {
    "some-base-skill": "^1.0.0"
  },
  "keywords": ["testing", "automation", "unit-test"]
}
```

| 字段 | 必填 | 说明 |
|------|:---:|------|
| `name` | 是 | 唯一标识，只允许小写字母、数字和连字符 |
| `version` | 是 | 语义化版本号，如 `1.0.0` |
| `description` | 是 | 一句话功能描述 |
| `author` | 是 | 作者名称 |
| `agent_types` | 否 | 支持的 Agent 类型，默认 `["cursor"]` |
| `dependencies` | 否 | 依赖的其他 Skill，格式 `{"name": "^1.0.0"}` |
| `keywords` | 否 | 搜索标签 |

### 6.4 编写 SKILL.md

`SKILL.md` 是 Skill 的核心内容——AI Agent 会读取并执行其中的指令。建议包含：

```markdown
# My Awesome Skill

## 角色
你是一个 XXX 专家，负责...

## 触发条件
当用户说「XXX」或需要 YYY 时使用本 Skill。

## 执行流程
1. 第一步...
2. 第二步...
3. 第三步...
```

### 6.5 发布到注册中心

进入 Skill 项目目录后执行发布命令：

```bash
# 进入 Skill 目录
cd my-awesome-skill

# 先编辑 skill.json：补全 description、author（以及按需调整 version）
# …

# 预检（校验格式，不实际上传）
skillhub publish --dry-run

# 确认无误后正式发布（需已 skillhub login）
skillhub publish
```

CLI 会自动校验 `skill.json`、打包目录内容并上传到 SkillHub。

**常见问题：**

| 错误 | 原因 | 解决 |
|------|------|------|
| `ManifestNotFound` | 当前目录没有 `skill.json` | `cd` 到含 `skill.json` 的目录 |
| `name must be a lowercase slug` | name 含大写或特殊字符 | 改为小写 + 数字 + 连字符 |
| `Not authenticated` | 未登录 | 先 `skillhub login` |
| `VersionConflictError` | 版本号已发布过 | 升级 version 后重试 |

**发布已有 Skill（非 init 创建的）：**

如果你已有一个 Skill 目录（如 `.cursor/skills/my-skill/`），只需在其中添加 `skill.json`，然后 `cd` 进去执行 `skillhub publish`。

### 6.6 发布新版本

修改代码后，更新 `skill.json` 中的 `version` 字段再发布即可。已发布的版本号不可重复使用。

```bash
# 修改 skill.json：version "1.0.0" → "1.1.0"
skillhub publish
```

---

## 7. Web 功能指南

### 7.1 登录与个人仪表盘

点击导航栏右上角的 **LOGIN** 按钮，在弹出的登录页面完成认证。登录后：

- 导航栏显示用户名和角色
- 可访问 **MY SKILLS** 页面，查看自己发布的所有 Skill 及其下载趋势
- 未发布过 Skill 时会显示空态引导

### 7.2 下载统计面板

访问导航栏的 **STATS** 查看全局统计：

- **概览卡片**：Skill 总数、总下载量、每 Skill 平均下载量
- **30 天下载趋势**：展示最近一个月的下载量变化
- **分类分布**：饼图展示各分类的下载占比
- **TOP 20 排行榜**：下载量最高的 Skill 列表，前三名金色高亮

### 7.3 Claude Code 集成指南页

访问导航栏的 **DOCS** 查看 Claude Code 集成步骤：

| 步骤 | 操作 | 命令 |
|:---:|------|------|
| 01 | 注册 Marketplace | `/plugin marketplace add {URL}` |
| 02 | 浏览可用 Skill | `/plugin marketplace list` |
| 03 | 安装 Skill | `/plugin install <skill-name>` |

---

## 8. Claude Code 用户专区

如果你使用 Claude Code 而非 Cursor，你有两种方式获取 SkillHub 上的 Skill：

**方式一：通过 SkillHub CLI（推荐）**

安装 CLI 后，使用 `--agent claude-code` 参数：

```bash
skillhub install code-reviewer --agent claude-code
```

**方式二：通过 Claude Code 原生命令**

无需额外安装 CLI，直接在 Claude Code 中操作：

```
/plugin marketplace add http://8.136.122.123/api/v1/marketplace.json
/plugin marketplace list
/plugin install demo-skill
```

**两种方式对比：**

| 特性 | SkillHub CLI | Claude Code 原生 |
|------|:---:|:---:|
| 依赖自动解析 | 支持 | 不支持 |
| 版本指定 | 支持 | 不支持 |
| 依赖树查看 | 支持 | 不支持 |
| 无需安装额外工具 | 需要 pip | 无需 |

---

## 9. CLI 命令速查表

下表中的 `skillhub` 均可按 [§0](#0-命令怎么敲先看这一段) 替换为 `skillhub_cli`、`python3 -m skillhub_cli` 等形式。

| 命令 | 说明 | 需要登录 |
|------|------|:---:|
| `skillhub health` | CLI 就绪检查 | 否 |
| `skillhub config discover <根地址>` | 从服务端拉取 registry / Keycloak 并写入 `~/.skillhub/config.toml` | 否 |
| `skillhub config show` | 打印当前生效配置（含环境变量覆盖） | 否 |
| `skillhub login` | 登录 SkillHub | 否 |
| `skillhub logout` | 退出登录 | 否 |
| `skillhub whoami` | 查看当前用户 | 是 |
| `skillhub search <query>` | 搜索 Skill | 否 |
| `skillhub info <name>` | 查看 Skill 详情 | 否 |
| `skillhub info <name> --versions` | 查看版本历史表 | 否 |
| `skillhub install <name>[@ver]` | 安装 Skill | 否 |
| `skillhub uninstall <name>` | 卸载 Skill | 否 |
| `skillhub update [name]` | 更新 Skill | 否 |
| `skillhub list` | 列出已安装 Skill | 否 |
| `skillhub outdated` | 检查过期 Skill | 否 |
| `skillhub deps <name>` | 查看**已安装** Skill 的依赖树（`--flat` / `--reverse`） | 否 |
| `skillhub check` | 检查依赖健康 | 否 |
| `skillhub init <name>` | 初始化 Skill 项目 | 否 |
| `skillhub publish` | 发布 Skill | 是 |

---

## 10. 常见问题

### 安装 CLI 时提示 "No matching distribution found"

当前解释器版本低于 3.9，或 `pip` 与 `python` 不是同一套环境。请用 `python3 --version` / `python --version` / `py -3 --version` 确认，并用 `python3 -m pip install …` 安装，避免混用多个 Python。

### `skillhub` 命令提示找不到（command not found / 不是内部或外部命令）

- **macOS**：多为只有 `python3`、或 Scripts 未进 PATH。请用 `python3 -m skillhub_cli …`，或将 Python 的 `bin`（或 `Scripts`）目录加入 PATH；仍可用 [§0](#0-命令怎么敲先看这一段)。
- **Windows**：常用 `python -m skillhub_cli …` 或 `py -3 -m skillhub_cli …`；安装后**重新打开**终端再试。
- **Linux**：确认 `pip install --user` 后，`~/.local/bin` 是否在 `PATH` 中。

### 从网页下载了 .tar.gz，解压后缺少依赖 Skill

设计如此：压缩包是**单包制品**，依赖由注册中心在 **CLI `install` 时** 通过解析接口拉取。请在项目根目录使用 **`skillhub install <name>[@版本]`**（不要加 `--skip-deps`），或按详情页依赖列表自行安装子 Skill。

### 终端里输入 `python` 提示 command not found（macOS）

系统可能只提供 `python3`。请全程使用 `python3` / `pip3`，或配置 `alias python=python3`（见 [§2 前提条件](#前提条件)）。

### 安装 Skill 后 Cursor 找不到

确认你在**项目根目录**执行了 `skillhub install`。CLI 使用当前工作目录作为安装基准路径，Skill 会被安装到 `<当前目录>/.cursor/skills/<name>/`。如果你在错误的目录下执行，Skill 会安装到意料之外的位置。

### 连接服务器超时

在浏览器中打开你使用的 Marketplace 地址，若网页正常而 CLI 仍超时，请检查：`SKILLHUB_REGISTRY_URL` 是否指向 **API 根**（与浏览器同源、无多余路径）、本机代理/VPN、以及防火墙。可执行 `skillhub config show` 查看当前生效的 registry。

### `skillhub config discover` 返回 404

说明服务端尚未提供 `GET /api/v1/public/cli-config`。请直接编辑 `~/.skillhub/config.toml`，或设置环境变量 `SKILLHUB_REGISTRY_URL` / `SKILLHUB_KEYCLOAK_URL`，参见 §2。

### 发布 Skill 提示认证失败

先执行 `skillhub login` 完成登录。登录成功后凭证会自动保存，后续命令无需重复登录。

### `skillhub deps <name>` 提示「未安装」

`deps` **仅针对当前项目已安装的 Skill**（依赖关系来自 `.installed.json`）。若尚未 `install`，请用 **`skillhub info <name>`** 查看注册中心声明的依赖，或使用 Web 详情页 **DEPENDENCIES**。

---

> **反馈与支持**：如遇到问题或有功能建议，请提交 Issue 或联系平台管理员。
