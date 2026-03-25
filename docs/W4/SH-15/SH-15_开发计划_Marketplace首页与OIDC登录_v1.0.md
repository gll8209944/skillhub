# SH-15 开发计划 — Marketplace 首页与 OIDC 登录 v1.0

| 项目 | 内容 |
|------|------|
| 任务包 | SH-15 — Marketplace 首页 + OIDC 登录 |
| 涉及子系统 | SS-WEB, SS-AUTH |
| 估算工时 | 1.5 天 (含联调) |

---

## 1. 开发任务分解

### Phase 1: API 客户端层 (M1) — 预计 2h

| 序号 | 任务 | 文件 | 依赖 |
|------|------|------|------|
| 1.1 | 定义 TypeScript 类型，对齐后端 Pydantic Schema | `src/api/types.ts` | 后端 API 文档 |
| 1.2 | 实现 fetch API 客户端 + 统一错误处理 | `src/api/client.ts` | types.ts |
| 1.3 | 验证类型定义与后端响应一致 | — | 后端运行中 |

**AC 覆盖**: 搜索、标签筛选、排序、分页的 API 调用基础

### Phase 2: 认证模块 (M2) — 预计 1h

| 序号 | 任务 | 文件 | 依赖 |
|------|------|------|------|
| 2.1 | 配置 OIDC 参数 (Keycloak skillhub-web 客户端) | `src/auth/oidc-config.ts` | Keycloak Realm 配置 |
| 2.2 | 安装 oidc-client-ts + react-oidc-context | `package.json` | — |

**AC 覆盖**: Keycloak OIDC 登录

### Phase 3: 数据层 Hooks (M3) — 预计 1.5h

| 序号 | 任务 | 文件 | 依赖 |
|------|------|------|------|
| 3.1 | 实现 TanStack Query hooks (列表/详情/统计/版本/依赖) | `src/hooks/useSkills.ts` | api/client.ts |
| 3.2 | 实现 debounce hook | `src/hooks/useSearch.ts` | — |
| 3.3 | 安装 @tanstack/react-query | `package.json` | — |

**AC 覆盖**: 搜索 debounce 300ms、数据加载

### Phase 4: 应用入口集成 (M6+M7) — 预计 1h

| 序号 | 任务 | 文件 | 依赖 |
|------|------|------|------|
| 4.1 | 包裹 AuthProvider + QueryClientProvider | `src/main.tsx` | M2, M3 |
| 4.2 | Ant Design ConfigProvider 暗色主题配置 | `src/main.tsx` | — |
| 4.3 | 确认路由配置正确 | `src/App.tsx` | — |

**AC 覆盖**: Ant Design 5 主题定制

### Phase 5: Layout 组件集成 (M4) — 预计 2h

| 序号 | 任务 | 文件 | 依赖 |
|------|------|------|------|
| 5.1 | 搜索框联动 URL searchParams | `src/components/Layout.tsx` | useSearch hook |
| 5.2 | 登录/登出按钮 + 用户信息展示 | `src/components/Layout.tsx` | react-oidc-context |
| 5.3 | 用户角色提取与显示 | `src/components/Layout.tsx` | OIDC token claims |

**AC 覆盖**: 登录按钮、用户头像、角色标识、登出

### Phase 6: Marketplace 页面集成 (M5) — 预计 2h

| 序号 | 任务 | 文件 | 依赖 |
|------|------|------|------|
| 6.1 | Mock 数据替换为 useSkillList hook 调用 | `src/pages/Marketplace.tsx` | useSkills hook |
| 6.2 | 分类筛选 → tags 参数传递 | `src/pages/Marketplace.tsx` | — |
| 6.3 | 排序控件 → sort/order 参数传递 | `src/pages/Marketplace.tsx` | — |
| 6.4 | 分页组件 → page 参数传递 | `src/pages/Marketplace.tsx` | — |
| 6.5 | 加载中 / 错误 / 空结果状态处理 | `src/pages/Marketplace.tsx` | — |

**AC 覆盖**: 卡片网格、搜索、筛选、排序、分页

### Phase 7: Vite Proxy 配置 — 预计 0.5h

| 序号 | 任务 | 文件 | 依赖 |
|------|------|------|------|
| 7.1 | 配置 /api 代理到后端 :8100 | `vite.config.ts` | — |

### Phase 8: 联调验证 — 预计 2h

| 序号 | 任务 | 说明 |
|------|------|------|
| 8.1 | 启动后端 + 前端，验证 API 列表集成 | curl + 浏览器 |
| 8.2 | 验证搜索 / 排序 / 筛选 / 分页 | 浏览器操作 |
| 8.3 | 验证 OIDC 登录 / 登出 | Keycloak + 浏览器 |
| 8.4 | 验证 TypeScript 编译 + Vite 构建 | `tsc --noEmit` + `pnpm build` |

---

## 2. 依赖关系

```
Phase 1 (API 客户端)
  ↓
Phase 2 (OIDC 配置) ←── 可并行
  ↓
Phase 3 (Hooks)    ←── 依赖 Phase 1
  ↓
Phase 4 (入口集成) ←── 依赖 Phase 2, 3
  ↓
Phase 5 (Layout)   ←── 依赖 Phase 2, 3, 4
  ↓
Phase 6 (Marketplace) ←── 依赖 Phase 3, 5
  ↓
Phase 7 (Proxy)    ←── 可并行
  ↓
Phase 8 (联调)     ←── 全部完成后
```

---

## 3. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| Keycloak Realm 未配置 skillhub-web 客户端 | OIDC 登录失败 | 联调前确认 Keycloak Realm 配置 |
| 后端 API 参数与前端类型不一致 | 运行时错误 | 通过 curl 预验证 API 响应格式 |
| Keycloak URL 硬编码 | 部署困难 | 记录为已知限制，后续通过环境变量注入 |
| 无前端单元测试 | 回归风险 | 后续任务包补充 (可选) |

---

## 4. 技术约束确认

| 约束项 | 要求 | 实际 | 状态 |
|--------|------|------|------|
| React | 19 | ^19.0.0 | ✅ |
| TypeScript | 5.5+ | ~5.7.0 | ✅ |
| Vite | 6 | ^6.2.0 | ✅ |
| Ant Design | 5+ | ^6.3.3 | ✅ (Ant Design 6, 向后兼容) |
| TanStack Query | 需要 | 5.94.5 | ✅ |
| oidc-client-ts | 需要 | 3.5.0 | ✅ |
| React Router | 7 | ^7.13.1 | ✅ |
| Zustand | 需要 | 未安装 | ⚠️ 用 URL searchParams 替代 (设计决策) |
