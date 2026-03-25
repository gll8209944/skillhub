# SH-15 测试设计 — Marketplace 首页与 OIDC 登录 v1.0

| 项目 | 内容 |
|------|------|
| 任务包 | SH-15 — Marketplace 首页 + OIDC 登录 |
| 涉及 DS | DS-WEB-015-01 ~ 06, DS-AUTH-015-01 ~ 03 |

---

## 1. 测试策略

| 层级 | 范围 | 工具 | 覆盖目标 |
|------|------|------|---------|
| 单元测试 | hooks、API client、工具函数 | Vitest + React Testing Library | 逻辑正确性 |
| 组件测试 | Marketplace 页面、Layout 组件 | Vitest + RTL + MSW | UI 状态切换 |
| 集成测试 | 前后端 API 联调 | curl / httpie | 接口一致性 |
| E2E 测试 | OIDC 登录流程 | 手动验证 / Playwright (可选) | 端到端流程 |

---

## 2. 测试用例设计

### TC-SH15-01: Marketplace 首页渲染

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-01 |
| 验证方式 | Demonstration |
| 优先级 | P0 |

**前置条件**: 后端 API 可用，返回至少 1 条 Skill 数据

**步骤**:
1. 访问 `/` 首页
2. 验证左侧分类栏渲染 6 个分类选项
3. 验证统计栏显示 TOTAL SKILLS 和 PAGE 数值
4. 验证排序控件显示 DOWNLOADS / UPDATED / NAME
5. 验证至少 1 个 Skill 卡片正确渲染

**预期结果**: 页面完整渲染，无空白区域，无 JS 错误

---

### TC-SH15-02: Skill 卡片字段展示

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-02 |
| 验证方式 | Demonstration |
| 优先级 | P0 |

**步骤**:
1. 观察任意 Skill 卡片
2. 验证显示 display_name (或 name fallback)
3. 验证显示 description
4. 验证显示版本号 Badge (如有)
5. 验证显示下载量 (格式化为 "1.2k")
6. 验证显示标签 (最多 3 个, 以 `#tag` 格式)

**预期结果**: 卡片展示 6 个核心字段

---

### TC-SH15-03: 搜索 debounce

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-03 |
| 验证方式 | Test |
| 优先级 | P0 |

**步骤**:
1. 在搜索框输入 "demo"
2. 验证 URL 立即变为 `?q=demo`
3. 验证 300ms 后触发 API 请求
4. 验证网络请求参数包含 `q=demo`
5. 验证结果列表更新为匹配项
6. 清空搜索框
7. 验证恢复默认列表

**预期结果**: 300ms debounce 后正确调用 API，URL 同步

---

### TC-SH15-04: 标签筛选

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-04 |
| 验证方式 | Demonstration |
| 优先级 | P0 |

**步骤**:
1. 点击左侧分类栏 "CODE QUALITY"
2. 验证分类高亮，API 请求包含 `tags=code-quality`
3. 验证 page 重置为 1
4. 点击某个 Skill 卡片上的 tag (如 `#devops`)
5. 验证分类切换到 "devops"，API 请求更新
6. 点击 "ALL SKILLS"
7. 验证 `tags` 参数不再发送

**预期结果**: 两种筛选方式统一工作，page 自动重置

---

### TC-SH15-05: 排序切换

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-05 |
| 验证方式 | Test |
| 优先级 | P0 |

**步骤**:
1. 默认排序为 DOWNLOADS (高亮)
2. 点击 [NAME]
3. 验证 API 请求包含 `sort=name`
4. 验证 page 重置为 1
5. 点击 [UPDATED]
6. 验证 API 请求更新为 `sort=updated`

**预期结果**: 排序切换正确传参，UI 高亮跟随

---

### TC-SH15-06: 分页

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-05 |
| 验证方式 | Test |
| 优先级 | P1 |

**前置条件**: 数据量 > 20 条 (跨页)

**步骤**:
1. 首页默认 page=1
2. 点击分页器 "2"
3. 验证 API 请求 `page=2`
4. 验证 Skill 列表更新为第 2 页数据
5. 切换排序
6. 验证 page 重置为 1

**预期结果**: 分页器正确联动 API

---

### TC-SH15-07: API 客户端错误处理

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-06 |
| 验证方式 | Test |
| 优先级 | P1 |

**步骤**:
1. 停止后端服务
2. 刷新页面
3. 验证显示错误提示 "Failed to load skills. Is the backend running?"
4. 启动后端服务
5. 刷新页面
6. 验证恢复正常显示

**预期结果**: 网络错误友好提示，恢复后正常工作

---

### TC-SH15-08: 空结果提示

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-03, DS-WEB-015-06 |
| 验证方式 | Demonstration |
| 优先级 | P1 |

**步骤**:
1. 搜索一个不存在的关键词 (如 "zzzzzzzzz")
2. 验证显示 "No skills found."
3. 验证无 JS 错误

**预期结果**: 空结果有友好提示

---

### TC-SH15-09: OIDC 登录

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-AUTH-015-01, DS-AUTH-015-02 |
| 验证方式 | Demonstration |
| 优先级 | P0 |

**前置条件**: Keycloak 服务可达 (`localhost:28080`)，`skillhub` Realm 已配置

**步骤**:
1. 未登录状态访问首页
2. 验证显示 LOGIN 按钮
3. 点击 LOGIN
4. 验证跳转到 Keycloak 登录页
5. 输入凭证 (`admin` / `admin123`)
6. 验证回调到首页
7. 验证显示用户头像 + 用户名 (uppercase)
8. 点击用户区域
9. 验证 Dropdown 显示角色 + LOGOUT 选项

**预期结果**: 完整 OIDC Authorization Code + PKCE 流程成功

---

### TC-SH15-10: OIDC 登出

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-AUTH-015-02 |
| 验证方式 | Demonstration |
| 优先级 | P0 |

**步骤**:
1. 已登录状态
2. 点击用户头像 → Dropdown → LOGOUT
3. 验证跳转到 Keycloak 登出页面
4. 验证回调到首页
5. 验证重新显示 LOGIN 按钮

**预期结果**: 登出后清除会话，恢复未登录状态

---

### TC-SH15-11: 应用 Provider 嵌套

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-AUTH-015-03 |
| 验证方式 | Inspection |
| 优先级 | P1 |

**步骤**:
1. 检查 `main.tsx` 源码
2. 验证 Provider 嵌套顺序: StrictMode > AuthProvider > QueryClientProvider > ConfigProvider > App
3. 验证 Ant Design 暗色主题配置
4. 验证品牌色 `#00F0FF`

**预期结果**: Provider 配置正确

---

### TC-SH15-12: 响应式布局

| 属性 | 值 |
|------|-----|
| 覆盖 DS | DS-WEB-015-01 |
| 验证方式 | Demonstration |
| 优先级 | P1 |

**步骤**:
1. 桌面端 (>= 1200px) 查看首页
2. 验证双栏布局：左侧分类 + 右侧卡片网格
3. 调整窗口宽度到平板 (768px~1024px)
4. 验证卡片网格自动调整列数

**预期结果**: CSS Grid `auto-fill, minmax(350px, 1fr)` 响应式工作

---

## 3. DS → TC 追溯矩阵

| DS ID | TC ID | TC 标题 |
|-------|-------|--------|
| DS-WEB-015-01 | TC-SH15-01 | 首页渲染 |
| DS-WEB-015-01 | TC-SH15-12 | 响应式布局 |
| DS-WEB-015-02 | TC-SH15-02 | 卡片字段 |
| DS-WEB-015-03 | TC-SH15-03 | 搜索 debounce |
| DS-WEB-015-03 | TC-SH15-08 | 空结果提示 |
| DS-WEB-015-04 | TC-SH15-04 | 标签筛选 |
| DS-WEB-015-05 | TC-SH15-05 | 排序切换 |
| DS-WEB-015-05 | TC-SH15-06 | 分页 |
| DS-WEB-015-06 | TC-SH15-07 | 错误处理 |
| DS-WEB-015-06 | TC-SH15-08 | 空结果提示 |
| DS-AUTH-015-01 | TC-SH15-09 | OIDC 登录 |
| DS-AUTH-015-02 | TC-SH15-09 | OIDC 登录 |
| DS-AUTH-015-02 | TC-SH15-10 | OIDC 登出 |
| DS-AUTH-015-03 | TC-SH15-11 | Provider 嵌套 |

**覆盖率**: 9 个 DS，全部至少被 1 个 TC 覆盖 ✅
