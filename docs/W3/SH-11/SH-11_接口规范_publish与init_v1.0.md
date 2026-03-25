# SH-11 接口规范 — publish + init

**任务包**: SH-11 | **Sprint**: W3 | **版本**: v1.0

---

## 1. CLI 命令接口

### 1.1 init

```bash
skillhub init <name> [--template basic|with-deps|orchestrator]
```

| 项 | 说明 |
|---|------|
| 功能 | 在当前目录下创建 `<name>/` 项目骨架 |
| 参数 | name (必填), --template (可选, 默认 basic) |
| 产出 | `<name>/skill.json` + `<name>/SKILL.md` + `<name>/README.md` |
| 退出码 | 0 成功, 1 目录已存在 |

### 1.2 publish

```bash
skillhub publish [--dry-run]
```

| 项 | 说明 |
|---|------|
| 功能 | 打包当前目录为 tar.gz 并发布到注册中心 |
| 参数 | --dry-run (可选, 仅校验打包) |
| 输出 | Rich panel 显示包摘要 → 确认 → 上传进度 → 成功/失败提示 |
| 退出码 | 0 成功, 1 校验失败/上传失败 |
| 前置 | 当前目录有 skill.json; 已登录 (非 dry-run 时) |

---

## 2. Python 内部接口

### 2.1 PublishPort 协议

```python
class PublishPort(Protocol):
    def create_skill(self, manifest: SkillManifest) -> dict: ...
    def upload_version(self, name: str, version: str, tarball: bytes, sha256: str) -> dict: ...
```

### 2.2 validate_manifest 纯函数

```python
def validate_manifest(m: SkillManifest) -> ValidationResult:
    """校验 SkillManifest 字段合法性。纯函数，无 IO。"""
```

### 2.3 Packager

```python
class Packager:
    def build(self, project_dir: Path) -> PackageBundle:
        """打包目录为 tar.gz，计算 SHA256。"""
```

---

## 3. 后端 API 端点（SH-05 已实现，CLI 调用）

| 端点 | 方法 | 说明 | 状态码 |
|------|------|------|--------|
| `/api/v1/skills` | POST | 创建 Skill | 201 / 409 |
| `/api/v1/skills/{name}/versions` | POST | 上传版本 (multipart) | 201 / 409 / 422 |

---

## 4. skill.json 格式

```json
{
  "name": "my-awesome-skill",
  "version": "1.0.0",
  "description": "A helpful skill for ...",
  "author": "alice",
  "agent_types": ["cursor", "claude-code"],
  "dependencies": {
    "some-lib": "^1.0.0"
  },
  "keywords": ["automation", "testing"]
}
```

### 校验规则

| 字段 | 规则 | 必填 |
|------|------|:----:|
| name | slug: `^[a-z0-9]([a-z0-9-]*[a-z0-9])?$` | ✅ |
| version | semver: `X.Y.Z` | ✅ |
| description | 非空字符串 | ✅ |
| author | 非空字符串 | ✅ |
| agent_types | 数组, 元素 ∈ {"cursor", "claude-code"} | ❌ |
| dependencies | dict[slug, semver_range] | ❌ |
| keywords | string[] | ❌ |

---

## 5. 模板定义

### basic

```json
{"name": "<name>", "version": "0.1.0", "description": "", "author": "", "agent_types": ["cursor"]}
```

### with-deps

```json
{"name": "<name>", "version": "0.1.0", "description": "", "author": "", "agent_types": ["cursor"], "dependencies": {"example-dep": "^1.0.0"}}
```

### orchestrator

```json
{"name": "<name>", "version": "0.1.0", "description": "", "author": "", "agent_types": ["cursor", "claude-code"], "dependencies": {}, "keywords": ["orchestrator"]}
```
