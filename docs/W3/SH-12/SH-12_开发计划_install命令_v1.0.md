# SH-12 开发计划 — install 命令

**任务包**: SH-12 | **Sprint**: W3 | **版本**: v1.0

---

## Phase 1: 域层 + 错误 (DS-CLI-013)

| 步骤 | 内容 | 产出 |
|------|------|------|
| 1.1 | domain/install.py — ResolvedPackage + InstallPlan + InstalledRecord | 域模型 |
| 1.2 | core/errors.py — +PackageNotFoundError, IntegrityError, DependencyResolutionError | 错误 |

## Phase 2: 基础设施 (DS-CLI-014~017)

| 步骤 | 内容 | 产出 |
|------|------|------|
| 2.1 | infrastructure/agent_layout.py — detect + install_path + extract | 布局适配器 |
| 2.2 | infrastructure/artifact_fetcher.py — download + verify | 下载器 |
| 2.3 | infrastructure/resolve_client.py — resolve → InstallPlan | 解析客户端 |
| 2.4 | infrastructure/install_registry.py — .installed.json CRUD | 清单管理 |
| 2.5 | TC-12-01~15 单元测试 | 15 UT |

## Phase 3: 应用层 + 命令层 (DS-CLI-013)

| 步骤 | 内容 | 产出 |
|------|------|------|
| 3.1 | application/install_usecase.py | 安装用例 |
| 3.2 | commands/install_cmd.py | Click install 命令 |
| 3.3 | main.py 注册命令 | 入口扩展 |
| 3.4 | TC-12-16~18 + TC-12-IT-01~08 | 3 UT + 8 IT |
