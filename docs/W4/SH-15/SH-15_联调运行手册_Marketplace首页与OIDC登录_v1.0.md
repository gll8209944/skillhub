# SH-15 联调运行手册 — Marketplace 首页 + OIDC 登录 v1.0

## 1. 前置条件

| 服务 | 端口 | 启动命令 |
|------|------|---------|
| PostgreSQL | 25432 | `docker compose up -d postgres` (infra/) |
| Redis | 26379 | `docker compose up -d redis` (infra/) |
| MinIO | 29000 | `docker compose up -d minio` (infra/) |
| Keycloak | 28080 | `docker compose up -d keycloak` (infra/) |
| 后端 API | 8100 | `cd skillhub && PYTHONPATH=src uv run uvicorn skillhub.main:app --port 8100` |
| 前端 Dev | 5173 | `cd skillhub/web && pnpm dev` |

## 2. 联调验证步骤

### 2.1 API 列表集成

```bash
# 验证后端 skills 列表 API
curl -s "http://localhost:8100/api/v1/skills?page=1&size=5"
# 预期: PaginatedSkillsResponse JSON

# 验证前端代理
curl -s "http://localhost:5173/api/v1/skills?page=1&size=5"
# 预期: 相同的 PaginatedSkillsResponse（通过 Vite proxy 转发）
```

### 2.2 搜索集成

```bash
curl -s "http://localhost:8100/api/v1/skills?q=demo&page=1&size=20"
# 前端: 在搜索框输入 "demo"，等待 300ms debounce 后自动发起请求
```

### 2.3 排序集成

```bash
curl -s "http://localhost:8100/api/v1/skills?sort=name&order=asc"
# 前端: 点击 [NAME] 排序按钮
```

### 2.4 标签筛选集成

```bash
curl -s "http://localhost:8100/api/v1/skills?tags=demo"
# 前端: 点击 skill 卡片上的 #demo tag
```

### 2.5 OIDC 登录

1. 打开 http://localhost:5173
2. 点击 LOGIN 按钮
3. 重定向到 Keycloak 登录页
4. 使用 `admin` / `admin123` 或 `developer` / `dev123` 登录
5. 回调到首页，显示用户头像和用户名
6. 点击用户头像，展示角色标识和 LOGOUT 按钮
7. 点击 LOGOUT 登出

### 2.6 Keycloak Well-Known

```bash
curl -s "http://localhost:28080/realms/skillhub/.well-known/openid-configuration" | python3 -m json.tool
# 预期: issuer = http://localhost:28080/realms/skillhub
```

## 3. 已知限制

- 搜索全文检索依赖后端 FTS 实现（`q=` 参数）；若后端未创建 tsvector 索引，搜索可能返回空结果
- OIDC 登录需要 Keycloak 服务可达（http://localhost:28080）
- SkillDetail 页面数据仍为 Mock（SH-16 范围）
