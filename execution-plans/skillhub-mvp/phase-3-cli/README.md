# Phase 3：CLI 核心命令（Week 3）

> **Sprint**: W3  
> **任务包**: SH-10 ~ SH-14  
> **追溯基线**: `docs/skillhub/se/Master_RTM.json`  
> **上级计划**: [`../README.md`](../README.md)

## 阶段目标

交付 SkillHub MVP 的 **命令行工具**：入口 **`skillhub`**（Click），覆盖 **登录与身份**、**Skill 脚手架与发布**、**安装与双 Agent 格式**、**发现与依赖可视化**、**更新 / 卸载 / 过期检查 / 一致性校验** 等完整生命周期。CLI 须 **跨平台**（macOS、Linux、Windows），并与 **Cursor**（`.cursor/skills/`）及 **Claude Code**（`.claude/plugins/`）两种 Agent 布局兼容。

## 技术栈（本阶段约束）

| 组件 | 版本 / 选型 |
|------|-------------|
| CLI 框架 | Click 8.1+ |
| 终端 UI | Rich 13.0+ |
| HTTP | httpx 0.27+（base_url、timeout、重试、`X-Request-ID`） |
| 凭据 | keyring 25.0+；回退 `~/.skillhub/credentials.json`（权限 600） |
| 打包与完整性 | Python `tarfile`、`hashlib`（SHA256） |
| 配置 | `~/.skillhub/config.toml`（`registry_url`、`default_agent` 等） |

## 子系统映射

| 子系统 | 说明 | Phase 3 涉及任务 |
|--------|------|------------------|
| SS-CLI | Click 入口、子命令、Rich 输出 | SH-10 ~ SH-14 |
| SS-AUTH | Device Authorization Grant、token 存储与刷新 | SH-10 |
| SS-PKG | skill.json、tar.gz 打包与校验 | SH-11 |
| SS-DEP | 依赖解析调用、安装记录、树形展示 | SH-12、SH-13、SH-14 |
| SS-API | httpx 调用注册中心与 `/resolve` 等 | SH-11 ~ SH-14 |

## 命令面概览（12+ 子命令）

| 领域 | 子命令 |
|------|--------|
| 身份 | `login`、`logout`、`whoami` |
| 包与发布 | `init`、`publish` |
| 安装 | `install` |
| 发现 | `search`、`info`、`list`、`deps` |
| 生命周期 | `update`、`uninstall`、`outdated`、`check` |

全局选项：`skillhub --version`、`skillhub --help`。

## 任务列表

| ID | 标题 | 依赖 | 状态 |
|----|------|------|:----:|
| [SH-10](./SH-10.md) | CLI 骨架 + login 命令 | SH-07 | ⬜ |
| [SH-11](./SH-11.md) | publish + init 命令 | SH-05、SH-10 | ⬜ |
| [SH-12](./SH-12.md) | install 命令（级联依赖 + 双格式） | SH-09、SH-10 | ⬜ |
| [SH-13](./SH-13.md) | search + info + list + deps 命令 | SH-06、SH-10 | ⬜ |
| [SH-14](./SH-14.md) | update + uninstall + outdated + check | SH-12 | ⬜ |

> **说明**: **SH-10** 完成后，**SH-11、SH-12、SH-13** 可在接口契约稳定的前提下 **并行**推进；**SH-14** 依赖 **SH-12**（`.installed.json` 与安装布局约定）。与后端的联调以 Phase 2 的 **SH-05 ~ SH-09** 契约为准。

## 阶段完成定义（Definition of Done）

- [ ] `skillhub` 全局 `--version` / `--help` 与 **SH-10 ~ SH-14** 验收项全部满足
- [ ] **Device Authorization Grant** 登录、token 存储（keyring 优先）、刷新与 `logout` / `whoami` 行为一致
- [ ] **publish / install** 路径上 **tar.gz + SHA256** 与 **skill.json** 校验与 API 对齐；**409** 等错误有友好 Rich 输出
- [ ] **双 Agent**：自动检测或 `--agent cursor|claude-code`；安装记录 **`.installed.json`** 字段约定统一
- [ ] **级联依赖**：调用 `/resolve`（SH-09）展示依赖树并经确认后安装；`check` 能报告冲突、缺失与损坏
- [ ] **单元 / 集成测试**：各任务 **Test Cases** 所列场景均有自动化覆盖（含 mock 登录与 token 刷新）

## 风险与注意事项

- **Windows 凭据**：keyring 后端因环境而异，须验证回退文件路径与 **600/0600** 语义在各平台可用（Windows 可用等效 ACL 或文档说明）。
- **路径与编码**：tar 打包须统一 **UTF-8** 元数据；避免在非 ASCII 路径下出现静默损坏。
- **Agent 目录结构**：Claude Code 与 Cursor 布局若升级，CLI 转换层应集中在 **单一 adapter 模块**，便于后续 Phase 4 与 Web 对齐。
