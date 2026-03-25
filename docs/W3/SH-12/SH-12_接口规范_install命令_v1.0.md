# SH-12 接口规范 — install 命令

**任务包**: SH-12 | **Sprint**: W3 | **版本**: v1.0

---

## 1. CLI 命令

```bash
skillhub install <name>[@version] [--agent cursor|claude-code] [--skip-deps]
```

| 参数 | 说明 |
|------|------|
| `<name>` | Skill 名称（slug 格式），必填 |
| `@version` | 指定版本，可选，默认最新 |
| `--agent` | 目标 Agent 格式，可选，默认自动检测 |
| `--skip-deps` | 跳过依赖安装 |

退出码: 0 成功, 1 失败

---

## 2. 后端 API（SH-09 已实现，CLI 调用）

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/resolve` | POST | 依赖解析 → 拓扑排序列表 |
| `/api/v1/skills/{name}/versions/{ver}/download` | GET | 下载 tar.gz |

---

## 3. .installed.json 格式

```json
{
  "my-skill": {
    "name": "my-skill",
    "version": "1.0.0",
    "agent_type": "cursor",
    "installed_at": "2026-03-22T10:00:00Z",
    "dependencies": ["dep-a", "dep-b"]
  }
}
```

---

## 4. 安装路径

| Agent | 路径 |
|-------|------|
| cursor | `.cursor/skills/<name>/` |
| claude-code | `.claude/plugins/<name>/` |
