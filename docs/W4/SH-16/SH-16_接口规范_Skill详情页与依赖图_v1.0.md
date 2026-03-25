# SH-16 接口规范 — Skill 详情页 + 依赖关系图

**任务包**: SH-16 | **Sprint**: W4 | **版本**: v1.0

---

## 后端 API（已有，前端调用）

| 端点 | 方法 | 参数 | 响应 | 来源 |
|------|------|------|------|------|
| `/api/v1/skills/{name}` | GET | — | `SkillDetailResponse` | SH-05 |
| `/api/v1/skills/{name}/versions/{version}` | GET | — | `VersionDetailResponse` | SH-05 |
| `/api/v1/skills/{name}/deps` | GET | `?version=X` (必填) | `DependencyTreeResponse` | SH-09 |
| `/api/v1/skills/{name}/rdeps` | GET | — | `ReverseDepsResponse` | SH-09 |

## 响应数据结构

### SkillDetailResponse

```json
{
  "name": "string",
  "namespace": "string",
  "display_name": "string",
  "description": "string",
  "category": "string",
  "latest_version": "string | null",
  "download_count": 0,
  "tags": ["string"],
  "created_at": "datetime",
  "updated_at": "datetime",
  "versions": [
    {
      "version": "string",
      "changelog": "string",
      "checksum_sha256": "string",
      "file_size": 0,
      "published_at": "datetime | null"
    }
  ]
}
```

### VersionDetailResponse

```json
{
  "version": "string",
  "changelog": "string",
  "checksum_sha256": "string",
  "s3_key": "string",
  "file_size": 0,
  "skill_meta": { "readme": "string", ... } | null,
  "published_at": "datetime | null",
  "dependencies": [
    { "name": "string", "version_constraint": "string", "optional": false }
  ]
}
```

### DependencyTreeResponse

```json
{
  "tree": {
    "name": "string",
    "version": "string",
    "children": [
      { "name": "string", "version": "string", "children": [] }
    ]
  }
}
```

## 前端路由

| 路由 | 组件 | 参数 |
|------|------|------|
| `/skills/:id` | `SkillDetail` | `id` = skill name |

## 前端 Hooks 接口

| Hook | 输入 | 输出 | queryKey |
|------|------|------|----------|
| `useSkillDetail(name)` | skill name | `SkillDetail` | `["skill", name]` |
| `useVersionDetail(name, version)` | name + version | `VersionDetailResponse` | `["version-detail", name, version]` |
| `useDependencyTree(name, version)` | name + version | `DependencyTreeResponse` | `["dep-tree", name, version]` |
