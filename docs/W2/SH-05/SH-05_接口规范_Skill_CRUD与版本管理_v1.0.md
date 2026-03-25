# SH-05 接口规范 — Skill CRUD + 版本管理 API

## DOC-IS (Interface Specification)

**任务包**: SH-05 | **版本**: V1.0 | **日期**: 2026-03-22

---

## 1. POST /api/v1/skills — 创建 Skill

**DS 映射**: DS-API-004, DS-API-006

**请求**:

```http
POST /api/v1/skills HTTP/1.1
Content-Type: application/json
```

```json
{
  "name": "code-reviewer",
  "namespace": "default",
  "description": "Automated code review skill with 7-dimension analysis",
  "tags": ["code-review", "automation"]
}
```

| 字段 | 类型 | 必填 | 约束 |
|------|------|:----:|------|
| name | string | ✅ | `^[a-z0-9_-]+(/[a-z0-9_-]+)?$`, max 128 |
| namespace | string | | default: "default", max 128 |
| display_name | string | | 为空时自动从 name 派生（如 "code-reviewer" → "Code Reviewer"） |
| description | string | | max 2000 |
| tags | string[] | | 每项 max 64 |

**响应 (201 Created)**:

```json
{
  "name": "code-reviewer",
  "namespace": "default",
  "display_name": "",
  "description": "Automated code review skill with 7-dimension analysis",
  "category": "general",
  "latest_version": null,
  "download_count": 0,
  "tags": ["code-review", "automation"],
  "created_at": "2026-03-22T12:00:00Z",
  "updated_at": "2026-03-22T12:00:00Z"
}
```

**错误响应**:

| 状态码 | 场景 | 错误码 |
|--------|------|--------|
| 409 | name 已存在 | SKILL_ALREADY_EXISTS |
| 422 | 字段校验失败 | VALIDATION_ERROR |

---

## 2. GET /api/v1/skills/{name} — Skill 详情

**DS 映射**: DS-API-004, DS-API-007

**请求**:

```http
GET /api/v1/skills/code-reviewer HTTP/1.1
```

**响应 (200 OK)**:

```json
{
  "name": "code-reviewer",
  "namespace": "default",
  "display_name": "",
  "description": "Automated code review skill with 7-dimension analysis",
  "category": "general",
  "latest_version": "1.1.0",
  "download_count": 42,
  "tags": ["code-review", "automation"],
  "created_at": "2026-03-22T12:00:00Z",
  "updated_at": "2026-03-22T14:00:00Z",
  "versions": [
    {
      "version": "1.1.0",
      "changelog": "Add security dimension",
      "checksum_sha256": "a1b2c3...",
      "file_size": 8192,
      "published_at": "2026-03-22T14:00:00Z"
    },
    {
      "version": "1.0.0",
      "changelog": "Initial release",
      "checksum_sha256": "d4e5f6...",
      "file_size": 7168,
      "published_at": "2026-03-22T12:30:00Z"
    }
  ]
}
```

**错误响应**:

| 状态码 | 场景 | 错误码 |
|--------|------|--------|
| 404 | name 不存在 | SKILL_NOT_FOUND |

---

## 3. PATCH /api/v1/skills/{name} — 更新描述/Tags

**DS 映射**: DS-API-004, DS-API-006

**请求**:

```http
PATCH /api/v1/skills/code-reviewer HTTP/1.1
Content-Type: application/json
```

```json
{
  "description": "Updated description",
  "tags": ["code-review", "automation", "security"]
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| description | string \| null | null 不更新 |
| tags | string[] \| null | null 不更新，非 null 则全量替换 |

**响应**: 同 201 Created 格式（返回更新后的 SkillSummaryResponse）。

**错误响应**:

| 状态码 | 场景 | 错误码 |
|--------|------|--------|
| 404 | name 不存在 | SKILL_NOT_FOUND |
| 403 | 非 owner/ADMIN（SH-07 对齐后启用） | PERMISSION_DENIED |

---

## 4. POST /api/v1/skills/{name}/versions — 发布版本

**DS 映射**: DS-API-005, DS-API-006, DS-PKG-004, DS-INFRA-006

**请求**:

```http
POST /api/v1/skills/code-reviewer/versions HTTP/1.1
Content-Type: multipart/form-data
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| file | binary | ✅ | tar.gz 包（须包含 skill.json），上限 50 MB |
| changelog | string | | 版本变更说明 |

**约束**: 文件大小 ≤ 50 MB，超过返回 413 Payload Too Large。

**响应 (201 Created)**:

```json
{
  "skill_name": "code-reviewer",
  "version": "1.1.0",
  "checksum_sha256": "a1b2c3d4e5f6...(64 chars)",
  "s3_key": "skills/code-reviewer/1.1.0/code-reviewer-1.1.0.tar.gz",
  "file_size": 8192,
  "dependencies_count": 2,
  "published_at": "2026-03-22T14:00:00Z"
}
```

**校验流水线**:

```
tar.gz 格式 → skill.json 提取 → SkillManifest schema → semver 校验 → SHA256 计算
```

**错误响应**:

| 状态码 | 场景 | 错误码 |
|--------|------|--------|
| 400 | tar.gz 格式非法 | INVALID_PACKAGE |
| 400 | skill.json 缺失 | INVALID_PACKAGE |
| 400 | semver 格式非法 | INVALID_SEMVER |
| 404 | Skill 不存在 | SKILL_NOT_FOUND |
| 409 | name+version 重复 | VERSION_CONFLICT |
| 422 | skill.json schema 校验失败 | VALIDATION_ERROR |

---

## 5. GET /api/v1/skills/{name}/versions/{version} — 版本详情

**DS 映射**: DS-API-005, DS-API-007

**请求**:

```http
GET /api/v1/skills/code-reviewer/versions/1.1.0 HTTP/1.1
```

**响应 (200 OK)**:

```json
{
  "version": "1.1.0",
  "changelog": "Add security dimension",
  "checksum_sha256": "a1b2c3...",
  "s3_key": "skills/code-reviewer/1.1.0/code-reviewer-1.1.0.tar.gz",
  "file_size": 8192,
  "skill_meta": {
    "name": "code-reviewer",
    "version": "1.1.0",
    "description": "...",
    "platforms": ["cursor", "claude-code"]
  },
  "published_at": "2026-03-22T14:00:00Z",
  "dependencies": [
    {"name": "common-utils", "version_constraint": ">=1.0.0,<2.0.0", "optional": false},
    {"name": "linter-rules", "version_constraint": ">=0.5.0", "optional": true}
  ]
}
```

**错误响应**:

| 状态码 | 场景 | 错误码 |
|--------|------|--------|
| 404 | Skill 或 Version 不存在 | SKILL_NOT_FOUND / VERSION_NOT_FOUND |

---

## 6. 统一错误响应格式

```json
{
  "error": {
    "code": "SKILL_NOT_FOUND",
    "message": "Skill 'xxx' not found",
    "detail": null
  }
}
```

| 错误码 | HTTP | 说明 |
|--------|------|------|
| SKILL_NOT_FOUND | 404 | Skill 不存在 |
| SKILL_ALREADY_EXISTS | 409 | Skill name 重复 |
| VERSION_NOT_FOUND | 404 | 版本不存在 |
| VERSION_CONFLICT | 409 | name+version 重复 |
| INVALID_PACKAGE | 400 | tar.gz/skill.json 非法 |
| INVALID_SEMVER | 400 | 版本号格式错误 |
| VALIDATION_ERROR | 422 | Pydantic 校验失败 |
| PERMISSION_DENIED | 403 | 权限不足（SH-07） |

---

## 7. 内部接口（Python 模块间）

### 7.1 SkillService → UploadValidator

```python
validator.validate(file_bytes: bytes) -> ValidatedPackage
# raises: InvalidPackageError (400), ValidationError (422)
```

### 7.2 SkillService → StorageAdapter

```python
storage.upload_skill_package(name: str, version: str, data: bytes) -> tuple[str, str, int]
# returns: (s3_key, sha256, file_size)
# raises: StorageError (500)
```

### 7.3 SkillService → SkillRepository

```python
repo.get_by_name(name: str) -> Skill | None
repo.create_skill(skill: Skill) -> Skill
repo.version_exists(skill_id: UUID, version: str) -> bool
repo.create_version(version: SkillVersion) -> SkillVersion
repo.create_dependencies(deps: list[SkillDependency]) -> None
repo.get_or_create_tags(tag_names: list[str]) -> list[Tag]
```
