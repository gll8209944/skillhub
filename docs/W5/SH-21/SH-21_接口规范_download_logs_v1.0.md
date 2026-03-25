# SH-21 — 接口规范（POST /api/v1/download-logs）

**版本**: v1.0  

## 端点

`POST /api/v1/download-logs`

## 认证与权限

- `Authorization: Bearer <JWT>`
- 角色：**DEVELOPER** 及以上（`require_role(Role.DEVELOPER)`）

## 请求体

```json
{
  "skill_name": "string",
  "version": "string"
}
```

| 字段 | 约束 |
|------|------|
| skill_name | 必填，1–256 字符 |
| version | 必填，1–64 字符 |

## 响应

| HTTP | 说明 |
|------|------|
| **201** | 已写入；body `{ "skill_name": "...", "version": "..." }` |
| **401** | 未认证 |
| **403** | 权限不足 |
| **404** | `skill_name` 对应 Skill 不存在 |
| **422** | 请求体验证失败（缺字段等） |

## 语义

- **非幂等**：每次成功调用创建一条 `download_logs` 记录并递增计数。
- OpenAPI：由 FastAPI `response_model=RecordDownloadResponse` 生成。
