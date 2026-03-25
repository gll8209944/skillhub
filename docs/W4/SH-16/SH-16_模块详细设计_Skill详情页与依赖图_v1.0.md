# SH-16 模块详细设计 — Skill 详情页 + 依赖关系图

**任务包**: SH-16 | **Sprint**: W4 | **版本**: v1.0

---

## 1. API 类型定义 (DS-WEB-DETAIL-005)

**文件**: `src/api/types.ts`（追加）

```typescript
export interface DependencyInfo {
  name: string;
  version_constraint: string;
  optional: boolean;
}

export interface VersionDetailResponse {
  version: string;
  changelog: string;
  checksum_sha256: string;
  s3_key: string;
  file_size: number;
  skill_meta: Record<string, unknown> | null;
  published_at: string | null;
  dependencies: DependencyInfo[];
}

export interface DependencyTreeNode {
  name: string;
  version: string;
  dependencies?: DependencyTreeNode[];
  optional_dependencies?: DependencyTreeNode[];
  cycle?: boolean;
}

export interface DependencyTreeResponse {
  tree: DependencyTreeNode;
}
```

## 2. API 客户端扩展 (DS-WEB-DETAIL-005)

**文件**: `src/api/client.ts`（追加）

```typescript
export function fetchVersionDetail(name: string, version: string): Promise<VersionDetailResponse> {
  return request<VersionDetailResponse>(
    `/skills/${encodeURIComponent(name)}/versions/${encodeURIComponent(version)}`
  );
}

export function fetchDependencyTree(name: string, version: string): Promise<DependencyTreeResponse> {
  return request<DependencyTreeResponse>(
    `/skills/${encodeURIComponent(name)}/deps?version=${encodeURIComponent(version)}`
  );
}
```

## 3. TanStack Query Hooks (DS-WEB-DETAIL-005)

**文件**: `src/hooks/useSkills.ts`（追加）

```typescript
export function useVersionDetail(name: string, version: string) {
  return useQuery({
    queryKey: ["version-detail", name, version],
    queryFn: () => fetchVersionDetail(name, version),
    enabled: !!name && !!version,
    staleTime: 60_000,
  });
}

export function useDependencyTree(name: string, version: string) {
  return useQuery({
    queryKey: ["dep-tree", name, version],
    queryFn: () => fetchDependencyTree(name, version),
    enabled: !!name && !!version,
    staleTime: 60_000,
  });
}
```

## 4. TreeNodeView 组件 (DS-WEB-DETAIL-004)

**内嵌于**: `src/pages/SkillDetail.tsx`

```typescript
const TreeNodeView: React.FC<{ node: DependencyTreeNode; depth?: number }> = ({ node, depth = 0 }) => {
  const [collapsed, setCollapsed] = useState(false);
  const hasChildren = node.children && node.children.length > 0;

  return (
    <div style={{ paddingLeft: depth > 0 ? '1.5rem' : 0 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', padding: '0.4rem 0',
        borderLeft: depth > 0 ? '1px solid var(--border-color)' : 'none',
        paddingLeft: depth > 0 ? '1rem' : 0 }}>
        {hasChildren ? <ChevronDown onClick={toggle} /> : <ChevronRight />}
        <Link to={`/skills/${node.name}`}>{node.name}</Link>
        <span>@{node.version}</span>
      </div>
      {hasChildren && !collapsed && node.children!.map(child => <TreeNodeView node={child} depth={depth+1} />)}
    </div>
  );
};
```

**设计要点**：
- 递归渲染，每层缩进 1.5rem + 左边框线
- 根节点（depth=0）显示为普通文本，子节点为 `<Link>` 可跳转
- 折叠/展开通过 `useState` 控制，图标 ChevronDown ↔ 旋转 -90deg

## 5. CodeBlock 组件 (DS-WEB-DETAIL-003)

**内嵌于**: `src/pages/SkillDetail.tsx`

```typescript
const CodeBlock: React.FC<{ className?: string; children?: React.ReactNode }> = ({ className, children, ...rest }) => {
  const isInline = !className;
  if (isInline) return <code style={{ background: 'rgba(0,255,65,0.08)', color: 'var(--accent-color)' }}>{children}</code>;
  return <code className={className} style={{ display: 'block', background: '#0a0a0a', border: '1px solid var(--border-color)', padding: '1rem' }}>{children}</code>;
};
```

## 6. SkillDetail 页面组件 (DS-WEB-DETAIL-001 + 002)

**文件**: `src/pages/SkillDetail.tsx`（全量重写）

### 状态管理
- `selectedVersion: string | undefined` — 用户选择的版本，默认 undefined
- `currentVersion` 派生：`selectedVersion ?? skill.latest_version ?? skill.versions[0].version`
- `copied: boolean` — 复制按钮反馈

### 数据流
```
useParams({ id }) → useSkillDetail(id) → skill 聚合信息
                  → useVersionDetail(id, currentVersion) → 版本详情 + 依赖列表
                  → useDependencyTree(id, currentVersion) → 嵌套树结构
```

### 页面结构
```
┌─ Breadcrumb: HOME / CATEGORY / SKILL_NAME ─────────────────────────┐
│                                                                     │
│ ┌─ Left (65%) ─────────────────────┐ ┌─ Right (30%) ──────────────┐ │
│ │ Title + Version Select + Tags    │ │ INSTALL box               │ │
│ │ ──────────────────────────       │ │ (terminal + copy btn)     │ │
│ │ Tabs:                            │ │ + COMPATIBILITY           │ │
│ │   README.md  │ VERSIONS │ DEPS  │ │ ─────────────────         │ │
│ │   ┌──────────────────────────┐   │ │ DOWNLOAD TREND            │ │
│ │   │ ReactMarkdown content   │   │ │ (AreaChart)               │ │
│ │   │ or version list         │   │ │ ─────────────────         │ │
│ │   │ or dep list + tree view │   │ │ META INFO                 │ │
│ │   └──────────────────────────┘   │ │ namespace/latest/pub/size │ │
│ └──────────────────────────────────┘ └────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

### 版本切换联动
1. 用户在 `<Select>` 中选择版本 → `setSelectedVersion(v)`
2. `currentVersion` 更新 → `useVersionDetail` 和 `useDependencyTree` 的 queryKey 变化
3. TanStack Query 自动 refetch → 依赖列表和依赖树更新
4. 安装命令也联动：`skillhub install name@{currentVersion}`
