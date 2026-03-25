# SH-11 开发计划 — publish + init

**任务包**: SH-11 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 开发阶段

### Phase 1: 域层 — Manifest 模型 + 校验器 (DS-CLI-010)

| 步骤 | 内容 | 产出 |
|------|------|------|
| 1.1 | 创建 `domain/manifest.py` — SkillManifest + PackageBundle + ValidationResult | 域模型 |
| 1.2 | 实现 validate_manifest 纯函数 | 校验逻辑 |
| 1.3 | 添加 ManifestNotFoundError / VersionConflictError 到 errors.py | 错误 |
| 1.4 | 编写 TC-11-01~06 单元测试 | 6 UT |

### Phase 2: 基础设施 — Packager + PublishClient (DS-CLI-011, 012)

| 步骤 | 内容 | 产出 |
|------|------|------|
| 2.1 | 创建 `infrastructure/packager.py` — tar.gz 打包 + SHA256 | 打包器 |
| 2.2 | 创建 `infrastructure/publish_client.py` — httpx API 调用 | 发布客户端 |
| 2.3 | 扩展 `application/ports.py` — 添加 PublishPort | 端口 |
| 2.4 | 编写 TC-11-07~16 单元测试 | 10 UT |

### Phase 3: 应用层 + 命令层 (DS-CLI-008, 009)

| 步骤 | 内容 | 产出 |
|------|------|------|
| 3.1 | 创建 `application/init_usecase.py` | init 用例 |
| 3.2 | 创建 `application/publish_usecase.py` | publish 用例 |
| 3.3 | 创建 `commands/init_cmd.py` | Click init 命令 |
| 3.4 | 创建 `commands/publish_cmd.py` | Click publish 命令 |
| 3.5 | 更新 `main.py` 注册新命令 | 入口扩展 |
| 3.6 | 编写 TC-11-17~18 + TC-11-IT-01~08 | 2 UT + 8 IT |

---

## 2. AC → Phase 映射

| AC | Phase |
|----|:-----:|
| `skillhub init <name>` 脚手架 | 3 |
| `--template` 预设模板 | 3 |
| `skillhub publish` 完整流程 | 1 + 2 + 3 |
| skill.json 校验 | 1 |
| 发布前确认面板 | 3 |
| 版本冲突提示 | 2 + 3 |
| tar.gz 打包排除规则 | 2 |
| `--dry-run` | 3 |
| Rich 输出 | 3 |
