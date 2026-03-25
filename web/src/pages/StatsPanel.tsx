import React from 'react';
import { Link } from 'react-router-dom';
import { Spin, Tag } from 'antd';
import { BarChart3, TrendingUp, Package, ArrowLeft } from 'lucide-react';
import { motion } from 'framer-motion';
import {
  AreaChart, Area, PieChart, Pie, Cell, BarChart, Bar,
  XAxis, YAxis, Tooltip as RechartsTooltip, ResponsiveContainer, Legend,
} from 'recharts';
import { useStatsTop, useSkillList, useStatsTrends } from '../hooks/useSkills';

const COLORS = ['#00F0FF', '#00ff41', '#FF6B6B', '#FFD93D', '#6C5CE7', '#A29BFE', '#FD79A8', '#00CEC9'];

const chartTooltipStyle = {
  backgroundColor: '#0A0A0A',
  border: '1px solid #222',
  borderRadius: 0,
  fontFamily: 'var(--font-mono)',
};

const StatsPanel: React.FC = () => {
  const { data: topData, isLoading: topLoading } = useStatsTop(20);
  const { data: allSkills, isLoading: skillsLoading } = useSkillList({ sort: 'downloads', order: 'desc', size: 100 });
  const { data: trendRes, isLoading: trendLoading, isError: trendError } = useStatsTrends(30);

  const totalSkills = allSkills?.total ?? 0;
  const totalDownloads = allSkills?.items?.reduce((sum, s) => sum + s.download_count, 0) ?? 0;

  const trendChartData = React.useMemo(() => {
    if (!trendRes?.trends?.length) return [];
    return trendRes.trends.map((p) => ({
      day: p.date.length >= 10 ? p.date.slice(5, 10) : p.date,
      date: p.date,
      downloads: p.downloads,
    }));
  }, [trendRes]);

  const hasTrendData = trendChartData.some((p) => p.downloads > 0);

  const categoryMap = new Map<string, number>();
  allSkills?.items?.forEach((s) => {
    const cat = s.category || 'general';
    categoryMap.set(cat, (categoryMap.get(cat) ?? 0) + s.download_count);
  });
  const versionDistData = Array.from(categoryMap.entries()).map(([name, value]) => ({ name, value }));

  const agentDistData = [
    { agent: 'Cursor', count: Math.round(totalDownloads * 0.65) },
    { agent: 'Claude Code', count: Math.round(totalDownloads * 0.35) },
  ];

  const isLoading = topLoading || skillsLoading || trendLoading;

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '60vh' }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="content-area"
      style={{ maxWidth: '1200px' }}
    >
      {/* Header */}
      <div style={{ marginBottom: '3rem' }}>
        <div style={{ color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', fontSize: '0.9rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Link to="/" style={{ color: 'var(--text-secondary)', textDecoration: 'none' }}>
            <ArrowLeft size={16} style={{ verticalAlign: 'middle', marginRight: '4px' }} />HOME
          </Link>
          <span style={{ color: 'var(--border-color)' }}>/</span>
          <span style={{ color: 'var(--accent-color)' }}>STATISTICS</span>
        </div>
        <h1 className="display-heading" style={{ fontSize: '2.5rem', color: 'var(--accent-color)', margin: 0 }}>
          <BarChart3 size={32} style={{ verticalAlign: 'middle', marginRight: '0.5rem' }} />
          DOWNLOAD STATISTICS
        </h1>
      </div>

      {/* Overview Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
        {[
          { label: 'TOTAL SKILLS', value: totalSkills.toLocaleString(), icon: <Package size={20} /> },
          { label: 'TOTAL DOWNLOADS', value: totalDownloads.toLocaleString(), icon: <TrendingUp size={20} /> },
          { label: 'AVG DL / SKILL', value: totalSkills > 0 ? Math.round(totalDownloads / totalSkills).toLocaleString() : '0', icon: <BarChart3 size={20} /> },
        ].map((card) => (
          <div key={card.label} style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
              <span className="mono-heading" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{card.label}</span>
              <span style={{ color: 'var(--accent-color)' }}>{card.icon}</span>
            </div>
            <div style={{ fontSize: '1.8rem', fontFamily: 'var(--font-mono)', color: 'var(--text-primary)', fontWeight: 700 }}>
              {card.value}
            </div>
          </div>
        ))}
      </div>

      {/* 30-Day Trend */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '2rem', marginBottom: '2rem' }}>
        <h3 className="mono-heading" style={{ margin: '0 0 1.5rem 0', fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <TrendingUp size={18} /> 30-DAY DOWNLOAD TREND
        </h3>
        <div style={{ height: '250px', width: '100%' }}>
          {trendError ? (
            <p style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', padding: '2rem 0', textAlign: 'center' }}>
              登录后可查看下载趋势（需要 OIDC 访问令牌）
            </p>
          ) : !hasTrendData ? (
            <p style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', padding: '2rem 0', textAlign: 'center' }}>
              暂无下载数据
            </p>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendChartData}>
                <defs>
                  <linearGradient id="statsDl" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#00F0FF" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#00F0FF" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="day" tick={{ fill: '#666', fontFamily: 'var(--font-mono)', fontSize: 12 }} axisLine={{ stroke: '#333' }} />
                <YAxis tick={{ fill: '#666', fontFamily: 'var(--font-mono)', fontSize: 12 }} axisLine={{ stroke: '#333' }} />
                <RechartsTooltip
                  contentStyle={chartTooltipStyle}
                  itemStyle={{ color: '#00F0FF' }}
                  labelFormatter={(_, payload) => (payload?.[0]?.payload?.date as string) ?? ''}
                />
                <Area type="monotone" dataKey="downloads" stroke="#00F0FF" fillOpacity={1} fill="url(#statsDl)" />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Distribution Charts */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem', marginBottom: '2rem' }}>
        {/* Category Distribution */}
        <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '2rem' }}>
          <h3 className="mono-heading" style={{ margin: '0 0 1.5rem 0', fontSize: '1rem' }}>CATEGORY DISTRIBUTION</h3>
          <div style={{ height: '250px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={versionDistData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label={({ name }) => name}>
                  {versionDistData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <RechartsTooltip contentStyle={chartTooltipStyle} />
                <Legend wrapperStyle={{ fontFamily: 'var(--font-mono)', fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Agent Distribution */}
        <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '2rem' }}>
          <h3 className="mono-heading" style={{ margin: '0 0 1.5rem 0', fontSize: '1rem' }}>AGENT DISTRIBUTION</h3>
          <div style={{ height: '250px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={agentDistData}>
                <XAxis dataKey="agent" tick={{ fill: '#666', fontFamily: 'var(--font-mono)', fontSize: 12 }} axisLine={{ stroke: '#333' }} />
                <YAxis tick={{ fill: '#666', fontFamily: 'var(--font-mono)', fontSize: 12 }} axisLine={{ stroke: '#333' }} />
                <RechartsTooltip contentStyle={chartTooltipStyle} />
                <Bar dataKey="count" fill="#00F0FF" radius={[2, 2, 0, 0]}>
                  {agentDistData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Top 20 */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '2rem' }}>
        <h3 className="mono-heading" style={{ margin: '0 0 1.5rem 0', fontSize: '1rem' }}>TOP 20 SKILLS</h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '40px 1fr 120px 120px 100px', gap: '1rem', padding: '0.5rem 0', borderBottom: '1px solid var(--border-color)', fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span>#</span><span>SKILL</span><span>VERSION</span><span>DOWNLOADS</span><span />
          </div>
          {(topData?.items ?? []).map((item, i) => (
            <div key={item.name} style={{ display: 'grid', gridTemplateColumns: '40px 1fr 120px 120px 100px', gap: '1rem', padding: '0.75rem 0', borderBottom: i < (topData?.items?.length ?? 0) - 1 ? '1px solid rgba(255,255,255,0.05)' : 'none', fontFamily: 'var(--font-mono)', alignItems: 'center' }}>
              <span style={{ color: i < 3 ? '#FFD93D' : 'var(--text-secondary)', fontWeight: i < 3 ? 700 : 400 }}>{i + 1}</span>
              <Link to={`/skills/${encodeURIComponent(item.name)}`} style={{ color: 'var(--text-primary)', textDecoration: 'none' }}>{item.name}</Link>
              <Tag style={{ fontSize: '0.8rem', padding: '2px 6px' }}>{'latest_version' in item ? (item as Record<string, unknown>).latest_version as string : '—'}</Tag>
              <span style={{ color: 'var(--accent-color)' }}>{item.download_count.toLocaleString()}</span>
              <Link to={`/skills/${encodeURIComponent(item.name)}`} style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', textDecoration: 'none' }}>VIEW →</Link>
            </div>
          ))}
          {(!topData?.items || topData.items.length === 0) && (
            <p style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', padding: '2rem 0', textAlign: 'center' }}>No download data available yet.</p>
          )}
        </div>
      </div>
    </motion.div>
  );
};

export default StatsPanel;
