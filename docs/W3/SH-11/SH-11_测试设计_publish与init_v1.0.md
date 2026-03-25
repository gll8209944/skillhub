# SH-11 测试设计 — publish + init

**任务包**: SH-11 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 测试策略

| 层级 | 数量 | 范围 |
|------|:----:|------|
| UT | ~18 | Manifest 校验 / Packager / PublishClient / UseCases |
| IT | ~8 | Click CliRunner 端到端 |
| **总计** | **~26** | |

---

## 2. 单元测试

### 2.1 DS-CLI-010: Manifest 校验

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-11-01 | 合法 manifest | valid=True, errors=[] |
| TC-11-02 | name 含大写 | valid=False, error 含 "slug" |
| TC-11-03 | version 非 semver | valid=False, error 含 "semver" |
| TC-11-04 | description 为空 | valid=False |
| TC-11-05 | author 为空 | valid=False |
| TC-11-06 | dependency name 非 slug | valid=False |

### 2.2 DS-CLI-011: Packager

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-11-07 | 正常打包 | 返回 PackageBundle, file_count > 0 |
| TC-11-08 | 排除 .git 目录 | tar 内无 .git/ |
| TC-11-09 | 排除 __pycache__ | tar 内无 __pycache__/ |
| TC-11-10 | SHA256 一致性 | 重新计算 SHA256 与 bundle.sha256 相同 |
| TC-11-11 | 空目录(仅 skill.json) | file_count = 1 |

### 2.3 DS-CLI-012: PublishClient

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-11-12 | upload_version 201 | 返回 response dict |
| TC-11-13 | upload_version 409 | raise VersionConflictError |
| TC-11-14 | upload_version 401 | raise httpx.HTTPStatusError |
| TC-11-15 | create_skill 201 | 返回 response dict |
| TC-11-16 | create_skill 409 | 返回 {"exists": True} |

### 2.4 DS-CLI-008 + 009: UseCases

| TC ID | 用例 | 预期 |
|-------|------|------|
| TC-11-17 | InitUseCase basic | 创建 3 文件 + skill.json 合法 |
| TC-11-18 | PublishUseCase 完整流程 | validate → package → publish 依次调用 |

---

## 3. 集成测试

| TC ID | 用例 | 方式 | 预期 |
|-------|------|------|------|
| TC-11-IT-01 | `skillhub init test-skill` | CliRunner | exit 0 + 目录创建 |
| TC-11-IT-02 | `skillhub init test-skill --template with-deps` | CliRunner | skill.json 含 dependencies |
| TC-11-IT-03 | `skillhub init` 无 name | CliRunner | exit 2 (missing arg) |
| TC-11-IT-04 | `skillhub publish --dry-run` | CliRunner + mock skill.json | exit 0 + "Dry run" |
| TC-11-IT-05 | `skillhub publish` 无 skill.json | CliRunner | exit 1 + "No skill.json" |
| TC-11-IT-06 | `skillhub publish` 校验失败 | CliRunner + invalid manifest | exit 1 + 错误提示 |
| TC-11-IT-07 | `skillhub publish` mock 成功 | CliRunner + mock API | exit 0 + "Published" |
| TC-11-IT-08 | `skillhub publish` mock 409 | CliRunner + mock 409 | exit 1 + "already exists" |

---

## 4. DS → TC 追溯

| DS ID | TC IDs |
|-------|--------|
| DS-CLI-008 | TC-11-17, IT-01, IT-02, IT-03 |
| DS-CLI-009 | TC-11-18, IT-04, IT-05, IT-06, IT-07, IT-08 |
| DS-CLI-010 | TC-11-01~06 |
| DS-CLI-011 | TC-11-07~11 |
| DS-CLI-012 | TC-11-12~16 |
