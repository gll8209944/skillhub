# SH-16 开发计划 — Skill 详情页 + 依赖关系图

**任务包**: SH-16 | **Sprint**: W4 | **版本**: v1.0

---

## Phase 1: API 层扩展

| 步骤 | 内容 | 产出 | DS |
|------|------|------|-----|
| 1.1 | `src/api/types.ts` 追加 VersionDetailResponse / DependencyInfo / DependencyTreeNode / DependencyTreeResponse | 类型定义 | DS-WEB-DETAIL-005 |
| 1.2 | `src/api/client.ts` 追加 fetchVersionDetail / fetchDependencyTree | API 客户端 | DS-WEB-DETAIL-005 |
| 1.3 | `src/hooks/useSkills.ts` 追加 useVersionDetail / useDependencyTree | TanStack Query Hooks | DS-WEB-DETAIL-005 |

## Phase 2: SkillDetail 页面重写

| 步骤 | 内容 | 产出 | DS |
|------|------|------|-----|
| 2.1 | 替换 Mock 数据 → useSkillDetail + useVersionDetail | 真实数据加载 | DS-WEB-DETAIL-001 |
| 2.2 | 添加版本下拉选择器 + 版本切换联动 | 版本切换 | DS-WEB-DETAIL-002 |
| 2.3 | 面包屑导航替换 "BACK TO MARKETPLACE" | 面包屑 | DS-WEB-DETAIL-001 |
| 2.4 | 加载中 / 404 / 错误状态 UI | 空态处理 | DS-WEB-DETAIL-001 |
| 2.5 | ReactMarkdown + 自定义 CodeBlock 组件 | README 渲染 | DS-WEB-DETAIL-003 |
| 2.6 | 右侧 sidebar 数据绑定（download_count / namespace / size / published） | Sidebar | DS-WEB-DETAIL-001 |

## Phase 3: 依赖关系图

| 步骤 | 内容 | 产出 | DS |
|------|------|------|-----|
| 3.1 | TreeNodeView 递归组件（折叠/展开 + 节点跳转） | 依赖树 | DS-WEB-DETAIL-004 |
| 3.2 | DEPENDENCIES Tab 集成：扁平列表 + 树形可视化 | Tab 内容 | DS-WEB-DETAIL-004 |
| 3.3 | 版本切换时自动刷新依赖树数据 | 联动 | DS-WEB-DETAIL-004 |

## Phase 4: 验证

| 步骤 | 内容 | 产出 |
|------|------|------|
| 4.1 | `tsc --noEmit` TypeScript 编译检查 | 零错误 |
| 4.2 | `pnpm build` 生产构建 | dist/ 输出 |
| 4.3 | 后端启动 + curl 逐条验证 API | 联调记录 |
| 4.4 | `pytest` 后端回归测试 | 全部通过 |
