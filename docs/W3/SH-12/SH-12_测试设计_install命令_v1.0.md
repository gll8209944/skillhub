# SH-12 测试设计 — install 命令

**任务包**: SH-12 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 测试策略

| 层级 | 数量 | 范围 |
|------|:----:|------|
| UT | ~18 | 域模型 / Agent布局 / Fetcher / ResolveClient / Registry / UseCase |
| IT | ~8 | Click CliRunner 端到端 |
| **总计** | **~26** | |

---

## 2. 单元测试

### DS-CLI-014: AgentLayoutAdapter

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-12-01 | detect: .cursor 存在 | 返回 "cursor" |
| TC-12-02 | detect: .claude 存在 | 返回 "claude-code" |
| TC-12-03 | detect: 两者都不存在 | 默认 "cursor" |
| TC-12-04 | install_path cursor | `.cursor/skills/<name>/` |
| TC-12-05 | install_path claude-code | `.claude/plugins/<name>/` |
| TC-12-06 | extract: tar.gz 解包到目标目录 | 文件正确解压 |

### DS-CLI-015: ArtifactFetcher

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-12-07 | download 200 | 返回 (bytes, sha256) |
| TC-12-08 | download 404 | raise PackageNotFoundError |
| TC-12-09 | verify 匹配 | True |
| TC-12-10 | verify 不匹配 | False |

### DS-CLI-016: ResolveClient

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-12-11 | resolve 200 | 返回 InstallPlan |
| TC-12-12 | resolve 422 | raise DependencyResolutionError |

### DS-CLI-017: InstallRegistry

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-12-13 | add + load 往返 | 数据一致 |
| TC-12-14 | remove 后不存在 | is_installed=False |
| TC-12-15 | load 空文件 | 返回空 dict |

### DS-CLI-013: InstallUseCase

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-12-16 | 完整流程: resolve→download→extract→register | 所有 mock 被调用 |
| TC-12-17 | skip-deps: 不调用 resolver | resolve 未调用 |
| TC-12-18 | SHA256 不匹配 | raise IntegrityError |

---

## 3. 集成测试

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-12-IT-01 | `skillhub install test-skill --skip-deps` mock | exit 0 + 目录创建 |
| TC-12-IT-02 | `skillhub install test-skill@1.0.0 --agent cursor` mock | exit 0 + .cursor 路径 |
| TC-12-IT-03 | `skillhub install test-skill --agent claude-code` mock | exit 0 + .claude 路径 |
| TC-12-IT-04 | `skillhub install nonexist` mock 404 | exit 1 + 错误提示 |
| TC-12-IT-05 | `skillhub install corrupt` mock SHA 不匹配 | exit 1 + integrity |
| TC-12-IT-06 | `skillhub install with-deps` mock 依赖树 | exit 0 + 多包安装 |
| TC-12-IT-07 | `skillhub install already-exists` 已安装 | 覆盖确认 |
| TC-12-IT-08 | `skillhub install` 无参数 | exit 2 |

---

## 4. DS → TC 追溯

| DS ID | TC IDs |
|-------|--------|
| DS-CLI-013 | TC-12-16~18, IT-01~08 |
| DS-CLI-014 | TC-12-01~06 |
| DS-CLI-015 | TC-12-07~10 |
| DS-CLI-016 | TC-12-11~12 |
| DS-CLI-017 | TC-12-13~15 |
