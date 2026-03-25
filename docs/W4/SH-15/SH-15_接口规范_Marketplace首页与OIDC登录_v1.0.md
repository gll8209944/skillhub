# SH-15 接口规范 — Marketplace 首页与 OIDC 登录 v1.0

| 项目 | 内容 |
|------|------|
| 任务包 | SH-15 — Marketplace 首页 + OIDC 登录 |
| 涉及接口 | IR-WEB-API (SS-WEB → SS-API), IR-WEB-AUTH (SS-WEB → SS-AUTH) |

---

## 1. IR-WEB-API: 前端 → 后端 REST API

> 前端通过 Vite proxy (`/api` → `http://localhost:8100`) 调用后端。
> 以下列出 SH-15 实际使用的后端 API 端点。

### 1.1 GET /api/v1/skills — Skill 列表与搜索

**请求参数** (Query):

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|:----:|--------|------|
| `q` | string | 否 | null | 全文搜索关键词 |
| `tags` | string | 否 | null | 标签筛选（逗号分隔） |
| `sort` | string | 否 | `"downloads"` | 排序字段: downloads / updated / name / relevance |
| `order` | string | 否 | `"desc"` | 排序方向: asc / desc |
| `page` | int | 否 | `1` | 页码 (≥1) |
| `size` | int | 否 | `20` | 每页数量 (1~100) |

**响应** (200):

```json
{
  "items": [
    {
      "name": "string",
      "namespace": "string",
      "display_name": "string",
      "description": "string",
      "category": "string",
      "latest_version": "string | null",
      "download_count": 0,
      "tags": ["string"],
      "created_at": "2026-01-01T00:00:00Z",
      "updated_at": "2026-01-01T00:00:00Z"
    }
  ],
  "total": 0,
  "page": 1,
  "size": 20,
  "pages": 0
}
```

**前端调用方式**:

```typescript
fetchSkills(params: SearchParams): Promise<PaginatedSkills>
// 内部构造 URLSearchParams，仅传入非空参数
```

### 1.2 GET /api/v1/skills/{name} — Skill 详情

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| `name` | string | Skill 唯一名称 (URL 编码) |

**响应** (200):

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
  "created_at": "2026-01-01T00:00:00Z",
  "updated_at": "2026-01-01T00:00:00Z",
  "versions": [
    {
      "version": "string",
      "changelog": "string",
      "checksum_sha256": "string",
      "file_size": 0,
      "published_at": "string | null"
    }
  ]
}
```

**前端调用**: `fetchSkillDetail(name): Promise<SkillDetail>`

### 1.3 GET /api/v1/stats/top — 下载量 TOP N

**请求参数**:

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `limit` | int | `20` | 返回数量 |

**响应** (200):

```json
{
  "items": [{ "name": "string", "download_count": 0 }],
  "limit": 20
}
```

**前端调用**: `fetchStatsTop(limit): Promise<StatsTopResponse>`

### 1.4 GET /api/v1/skills/{name}/versions/{version} — 版本详情

**路径参数**: `name`, `version` (均 URL 编码)

**响应** (200):

```json
{
  "version": "string",
  "changelog": "string",
  "checksum_sha256": "string",
  "s3_key": "string",
  "file_size": 0,
  "skill_meta": {},
  "published_at": "string | null",
  "dependencies": [
    { "name": "string", "version_constraint": "string", "optional": false }
  ]
}
```

**前端调用**: `fetchVersionDetail(name, version): Promise<VersionDetailResponse>`

### 1.5 GET /api/v1/skills/{name}/deps — 依赖树

**路径参数**: `name`  
**查询参数**: `version` (string)

**响应** (200):

```json
{
  "tree": {
    "name": "string",
    "version": "string",
    "dependencies": [
      {
        "name": "string",
        "version": "string",
        "dependencies": [],
        "optional_dependencies": [],
        "cycle": false
      }
    ],
    "optional_dependencies": [],
    "cycle": false
  }
}
```

**前端调用**: `fetchDependencyTree(name, version): Promise<DependencyTreeResponse>`

### 1.6 GET /api/v1/info — 服务信息

**响应** (200): 服务元数据 JSON

---

## 2. IR-WEB-AUTH: 前端 → Keycloak OIDC

### 2.1 OIDC Discovery

| 项目 | 值 |
|------|-----|
| Discovery URL | `http://localhost:28080/realms/skillhub/.well-known/openid-configuration` |
| Issuer | `http://localhost:28080/realms/skillhub` |

### 2.2 Authorization Code + PKCE Flow

```
1. 前端调用 signinRedirect()
   → 浏览器跳转: GET /realms/skillhub/protocol/openid-connect/auth
     ?client_id=skillhub-web
     &response_type=code
     &scope=openid+profile+email
     &redirect_uri=http://localhost:5173/
     &code_challenge={S256_HASH}
     &code_challenge_method=S256
     &state={random}
     &nonce={random}

2. 用户在 Keycloak 页面登录

3. Keycloak 回调:
   → GET http://localhost:5173/?code={auth_code}&state={state}

4. oidc-client-ts 自动用 auth_code + code_verifier 换取 token:
   → POST /realms/skillhub/protocol/openid-connect/token
     grant_type=authorization_code
     &code={auth_code}
     &redirect_uri=http://localhost:5173/
     &client_id=skillhub-web
     &code_verifier={verifier}

5. 获取 access_token + id_token + refresh_token
   → 存储到 sessionStorage
   → auth.isAuthenticated = true
```

### 2.3 Token 信息（id_token claims）

| Claim | 用途 |
|-------|------|
| `preferred_username` | 显示用户名 |
| `name` | fallback 用户名 |
| `realm_access.roles` | 角色列表 (如 ["ADMIN", "VIEWER"]) |
| `email` | 用户邮箱 |

### 2.4 登出流程

```
前端调用 signoutRedirect()
→ GET /realms/skillhub/protocol/openid-connect/logout
  ?id_token_hint={id_token}
  &post_logout_redirect_uri=http://localhost:5173/
→ Keycloak 清除会话 → 跳回前端
```

### 2.5 静默刷新

- `automaticSilentRenew: true`
- oidc-client-ts 在 access_token 过期前自动通过 iframe 静默刷新
- 如 refresh 失败，`auth.isAuthenticated` 变为 false

---

## 3. 错误处理

### 3.1 HTTP 错误（API 层）

| HTTP 状态码 | 处理方式 |
|------------|---------|
| 200 | 正常返回 JSON |
| 4xx/5xx | 尝试解析 `res.json().error.message`，fallback `HTTP {status}` |

### 3.2 网络错误

| 场景 | 表现 |
|------|------|
| 后端不可达 | `isError=true` → 显示 "Failed to load skills. Is the backend running?" |
| 搜索无结果 | `skills.length === 0` → 显示 "No skills found." |
| 加载中 | `isLoading=true` → 显示 Ant Design Spin |
