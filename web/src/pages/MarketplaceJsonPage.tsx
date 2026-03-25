import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Button, Spin, Tooltip, message } from 'antd';
import { ArrowLeft, Copy, CheckCircle2, FileJson } from 'lucide-react';
import { motion } from 'framer-motion';
import { useMarketplaceJson } from '../hooks/useSkills';

const MarketplaceJsonPage: React.FC = () => {
  const { data, isLoading } = useMarketplaceJson();
  const [copied, setCopied] = useState<'url' | 'json' | null>(null);

  const jsonStr = data ? JSON.stringify(data, null, 2) : '';
  const apiUrl = `${window.location.origin}/api/v1/marketplace.json`;

  const handleCopy = (text: string, type: 'url' | 'json') => {
    navigator.clipboard.writeText(text);
    setCopied(type);
    message.success({ content: 'Copied!', style: { borderRadius: 0, fontFamily: 'var(--font-mono)' } });
    setTimeout(() => setCopied(null), 2000);
  };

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
      {/* Breadcrumb */}
      <div style={{ marginBottom: '3rem' }}>
        <div style={{ color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', fontSize: '0.9rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Link to="/" style={{ color: 'var(--text-secondary)', textDecoration: 'none' }}>
            <ArrowLeft size={16} style={{ verticalAlign: 'middle', marginRight: '4px' }} />HOME
          </Link>
          <span style={{ color: 'var(--border-color)' }}>/</span>
          <span style={{ color: 'var(--accent-color)' }}>MARKETPLACE.JSON</span>
        </div>
        <h1 className="display-heading" style={{ fontSize: '2.5rem', color: 'var(--accent-color)', margin: 0 }}>
          <FileJson size={32} style={{ verticalAlign: 'middle', marginRight: '0.5rem' }} />
          MARKETPLACE.JSON
        </h1>
      </div>

      {/* URL bar */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '1.5rem', marginBottom: '2rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <span className="mono-heading" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '0.5rem' }}>ENDPOINT URL</span>
            <code style={{ fontFamily: 'var(--font-mono)', color: '#00ff41', fontSize: '1rem' }}>{apiUrl}</code>
          </div>
          <Tooltip title="Copy URL">
            <Button
              type="text"
              icon={copied === 'url' ? <CheckCircle2 size={16} color="#00ff41" /> : <Copy size={16} color="var(--text-secondary)" />}
              onClick={() => handleCopy(apiUrl, 'url')}
            />
          </Tooltip>
        </div>
      </div>

      {/* JSON Preview */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '2rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <h3 className="mono-heading" style={{ margin: 0, fontSize: '1rem' }}>JSON PREVIEW</h3>
            {data && (
              <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                {data.skills.length} skills · schema v{data.schema_version} · generated {new Date(data.generated_at).toLocaleString()}
              </span>
            )}
          </div>
          <Tooltip title="Copy JSON">
            <Button
              type="text"
              icon={copied === 'json' ? <CheckCircle2 size={16} color="#00ff41" /> : <Copy size={16} color="var(--text-secondary)" />}
              onClick={() => handleCopy(jsonStr, 'json')}
            />
          </Tooltip>
        </div>
        <pre style={{
          background: '#0a0a0a',
          border: '1px solid var(--border-color)',
          padding: '1.5rem',
          overflow: 'auto',
          maxHeight: '600px',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.85rem',
          lineHeight: 1.6,
          color: '#00ff41',
          margin: 0,
        }}>
          {jsonStr || 'No data available.'}
        </pre>
      </div>
    </motion.div>
  );
};

export default MarketplaceJsonPage;
