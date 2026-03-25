import React, { lazy, Suspense, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Spin, Alert } from 'antd';
import {
  Box, Search, PenTool, Code, Layers, Play,
  CheckSquare, Shield, Rocket, FileText, Wrench,
} from 'lucide-react';
import { useSkillList } from '../hooks/useSkills';
import { useDebouncedValue } from '../hooks/useSearch';
import type { SkillSummary } from '../api/types';

const MarketplaceMotionGrid = lazy(() => import('./MarketplaceMotionGrid'));

const CATEGORY_META: { id: string; label: string; icon: React.ReactNode }[] = [
  { id: 'all', label: 'ALL SKILLS', icon: <Box size={16} /> },
  { id: '需求分析', label: '需求分析', icon: <Search size={16} /> },
  { id: '架构与技术选型', label: '架构与技术选型', icon: <Layers size={16} /> },
  { id: '设计与创意', label: '设计与创意', icon: <PenTool size={16} /> },
  { id: '代码开发', label: '代码开发', icon: <Code size={16} /> },
  { id: '流程与编排', label: '流程与编排', icon: <Play size={16} /> },
  { id: '测试验证', label: '测试验证', icon: <CheckSquare size={16} /> },
  { id: '质量门禁', label: '质量门禁', icon: <Shield size={16} /> },
  { id: '发布管理', label: '发布管理', icon: <Rocket size={16} /> },
  { id: '成果物格式化', label: '成果物格式化', icon: <FileText size={16} /> },
  { id: '环境准备', label: '环境准备', icon: <Wrench size={16} /> },
  { id: 'Skill基建', label: 'Skill 基建', icon: <Box size={16} /> },
];

function formatDownloads(n: number): string {
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return String(n);
}

function toGridCard(s: SkillSummary) {
  return {
    id: s.name,
    name: s.name,
    desc: s.description || s.display_name || s.name,
    dl: formatDownloads(s.download_count),
    ver: s.latest_version ?? '0.0.0',
    tags: s.tags.slice(0, 3),
  };
}

const Marketplace: React.FC = () => {
  const [searchParams] = useSearchParams();
  const queryFromUrl = searchParams.get('q') ?? '';
  const debouncedQuery = useDebouncedValue(queryFromUrl.trim(), 300);
  const searchQ = debouncedQuery.length > 0 ? debouncedQuery : undefined;

  const [activeCategory, setActiveCategory] = useState('all');
  const [sort, setSort] = useState<'downloads' | 'updated'>('downloads');

  const sortField = sort === 'downloads' ? 'downloads' : 'updated';

  /**
   * 用于侧边栏分类计数（不带 q）。须与后端 `GET /skills` 的 size 上限一致（目前 le=100），
   * 否则返回 422，React Query 无 data，侧边栏与 CATEGORIES 会恒为 0。
   */
  const { data: countData } = useSkillList({
    size: 100,
    sort: sortField,
    order: 'desc',
    category: undefined,
  });

  const { data, isLoading, error } = useSkillList({
    size: 100,
    sort: sortField,
    order: 'desc',
    category: activeCategory === 'all' ? undefined : activeCategory,
    q: searchQ,
  });

  const allSkills = data?.items ?? [];
  const totalCount = data?.total ?? 0;

  const categoryCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const s of countData?.items ?? []) {
      const cat = (s.category?.trim() || 'other');
      counts[cat] = (counts[cat] ?? 0) + 1;
    }
    return counts;
  }, [countData]);

  const totalDownloads = useMemo(() => {
    return allSkills.reduce((sum, s) => sum + s.download_count, 0);
  }, [allSkills]);

  const gridCards = useMemo(() => allSkills.map(toGridCard), [allSkills]);

  return (
    <div style={{ display: 'flex', width: '100%', height: '100%' }}>
      <aside className="sidebar">
        <div style={{ marginBottom: '2rem' }}>
          <div className="mono-heading" style={{ color: 'var(--text-secondary)', marginBottom: '1rem', fontSize: '0.85rem' }}>
            CATEGORIES
          </div>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {CATEGORY_META.map(cat => {
              const isActive = cat.id === activeCategory;
              const count =
                cat.id === 'all'
                  ? (countData?.total ?? 0)
                  : (categoryCounts[cat.id] ?? 0);
              return (
                <li key={cat.id}>
                  <a
                    href="#"
                    onClick={(e) => { e.preventDefault(); setActiveCategory(cat.id); }}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '0.5rem 0.75rem',
                      color: isActive ? 'var(--accent-color)' : 'var(--text-primary)',
                      textDecoration: 'none',
                      background: isActive ? 'rgba(0, 240, 255, 0.1)' : 'transparent',
                      borderLeft: isActive ? '2px solid var(--accent-color)' : '2px solid transparent',
                      transition: 'all 0.2s',
                      fontFamily: 'var(--font-mono)',
                      fontSize: '0.9rem'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      {cat.icon}
                      <span>{cat.label}</span>
                    </div>
                    <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>{count}</span>
                  </a>
                </li>
              );
            })}
          </ul>
        </div>
      </aside>

      <div className="content-area">
        {/* Stats Bar */}
        <div style={{
          display: 'flex',
          gap: '2rem',
          marginBottom: '2rem',
          padding: '1.5rem',
          background: 'var(--panel-bg)',
          border: '1px solid var(--border-color)',
          borderLeft: '4px solid var(--accent-color)'
        }}>
          <div>
            <div style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>TOTAL SKILLS</div>
            <div className="display-heading" style={{ fontSize: '2rem', color: 'var(--text-primary)' }}>
              {isLoading ? '—' : totalCount}
            </div>
          </div>
          <div style={{ width: '1px', background: 'var(--border-color)' }}></div>
          <div>
            <div style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>TOTAL DOWNLOADS</div>
            <div className="display-heading" style={{ fontSize: '2rem', color: 'var(--text-primary)' }}>
              {isLoading ? '—' : formatDownloads(totalDownloads)}
            </div>
          </div>
          <div style={{ width: '1px', background: 'var(--border-color)' }}></div>
          <div>
            <div style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', fontFamily: 'var(--font-mono)' }}>CATEGORIES</div>
            <div className="display-heading" style={{ fontSize: '2rem', color: 'var(--text-primary)' }}>
              {isLoading ? '—' : Object.keys(categoryCounts).length}
            </div>
          </div>
        </div>

        {/* Grid Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
          <h2 className="mono-heading" style={{ margin: 0, fontSize: '1.2rem' }}>
            {activeCategory === 'all' ? 'ALL SKILLS' : activeCategory.toUpperCase().replace(/-/g, ' ')}
          </h2>
          <div style={{ display: 'flex', gap: '10px', fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
            <span
              style={{ color: sort === 'downloads' ? 'var(--accent-color)' : 'var(--text-secondary)', cursor: 'pointer' }}
              onClick={() => setSort('downloads')}
            >
              [DOWNLOADS]
            </span>
            <span
              style={{ color: sort === 'updated' ? 'var(--accent-color)' : 'var(--text-secondary)', cursor: 'pointer' }}
              onClick={() => setSort('updated')}
            >
              [RECENT]
            </span>
          </div>
        </div>

        {error && (
          <Alert
            type="error"
            showIcon
            message="无法加载技能列表"
            description={String(error)}
            style={{ marginBottom: '1.5rem' }}
          />
        )}

        {isLoading ? (
          <div style={{ display: 'flex', justifyContent: 'center', padding: '4rem' }}>
            <Spin size="large" />
          </div>
        ) : (
          <Suspense
            fallback={
              <div style={{ display: 'flex', justifyContent: 'center', padding: '4rem' }}>
                <Spin size="large" />
              </div>
            }
          >
            <MarketplaceMotionGrid skills={gridCards} />
          </Suspense>
        )}
      </div>
    </div>
  );
};

export default Marketplace;
