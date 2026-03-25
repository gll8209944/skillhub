import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Button, Tooltip, message } from 'antd';
import { ArrowLeft, Copy, CheckCircle2, Cpu, ChevronRight } from 'lucide-react';
import { motion } from 'framer-motion';

const ClaudeCodeGuide: React.FC = () => {
  const [copied, setCopied] = useState<string | null>(null);
  const marketplaceUrl = `${window.location.origin}/api/v1/marketplace.json`;

  const handleCopy = (text: string, key: string) => {
    navigator.clipboard.writeText(text);
    setCopied(key);
    message.success({ content: 'Copied!', style: { borderRadius: 0, fontFamily: 'var(--font-mono)' } });
    setTimeout(() => setCopied(null), 2000);
  };

  const steps = [
    {
      num: '01',
      title: 'ADD MARKETPLACE',
      desc: 'Register the SkillHub marketplace in Claude Code',
      cmd: `/plugin marketplace add ${marketplaceUrl}`,
    },
    {
      num: '02',
      title: 'BROWSE SKILLS',
      desc: 'List available skills from the marketplace',
      cmd: '/plugin marketplace list',
    },
    {
      num: '03',
      title: 'INSTALL A SKILL',
      desc: 'Install a skill by name',
      cmd: '/plugin install <skill-name>',
    },
  ];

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
          <span style={{ color: 'var(--accent-color)' }}>CLAUDE CODE</span>
        </div>
        <h1 className="display-heading" style={{ fontSize: '2.5rem', color: 'var(--accent-color)', margin: 0 }}>
          <Cpu size={32} style={{ verticalAlign: 'middle', marginRight: '0.5rem' }} />
          CLAUDE CODE INTEGRATION
        </h1>
        <p style={{ fontSize: '1.1rem', color: 'var(--text-secondary)', marginTop: '1rem', fontFamily: 'var(--font-mono)' }}>
          Use SkillHub skills natively in Claude Code through the marketplace.json registry.
        </p>
      </div>

      {/* Steps */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', marginBottom: '3rem' }}>
        {steps.map((step) => (
          <div key={step.num} style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '2rem' }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '1.5rem' }}>
              <div style={{
                background: 'rgba(0, 240, 255, 0.1)',
                border: '1px solid var(--accent-color)',
                width: '48px', height: '48px',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontFamily: 'var(--font-mono)', fontSize: '1.2rem', fontWeight: 700,
                color: 'var(--accent-color)', flexShrink: 0,
              }}>
                {step.num}
              </div>
              <div style={{ flex: 1 }}>
                <h3 className="mono-heading" style={{ margin: '0 0 0.5rem 0', fontSize: '1.1rem' }}>{step.title}</h3>
                <p style={{ color: 'var(--text-secondary)', margin: '0 0 1rem 0', fontFamily: 'var(--font-mono)' }}>{step.desc}</p>
                <div style={{
                  background: '#000',
                  border: '1px solid #333',
                  padding: '1rem',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  fontFamily: 'var(--font-mono)',
                  color: '#00ff41',
                }}>
                  <span>
                    <span style={{ color: '#888', marginRight: '8px' }}>$</span>
                    {step.cmd}
                  </span>
                  <Tooltip title="Copy">
                    <Button
                      type="text"
                      icon={copied === step.num ? <CheckCircle2 size={16} color="#00ff41" /> : <Copy size={16} color="var(--text-secondary)" />}
                      onClick={() => handleCopy(step.cmd, step.num)}
                    />
                  </Tooltip>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Comparison Table */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '2rem', marginBottom: '2rem' }}>
        <h3 className="mono-heading" style={{ margin: '0 0 1.5rem 0', fontSize: '1rem' }}>CURSOR vs CLAUDE CODE</h3>
        <div style={{ display: 'grid', gridTemplateColumns: '200px 1fr 1fr', fontFamily: 'var(--font-mono)', fontSize: '0.9rem' }}>
          <div style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-color)', color: 'var(--text-secondary)' }}>FEATURE</div>
          <div style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-color)', color: '#00F0FF' }}>CURSOR</div>
          <div style={{ padding: '0.75rem', borderBottom: '1px solid var(--border-color)', color: '#00ff41' }}>CLAUDE CODE</div>

          {[
            ['Install', 'skillhub install <name>', '/plugin install <name>'],
            ['Format', '.cursor/skills/ directory', 'CLAUDE.md files'],
            ['Discovery', 'Web UI + CLI search', 'marketplace.json registry'],
            ['Auth', 'OIDC token', 'marketplace.json (public)'],
          ].map(([feat, cursor, claude]) => (
            <React.Fragment key={feat}>
              <div style={{ padding: '0.75rem', borderBottom: '1px solid rgba(255,255,255,0.05)', color: 'var(--text-secondary)' }}>{feat}</div>
              <div style={{ padding: '0.75rem', borderBottom: '1px solid rgba(255,255,255,0.05)', color: 'var(--text-primary)' }}>{cursor}</div>
              <div style={{ padding: '0.75rem', borderBottom: '1px solid rgba(255,255,255,0.05)', color: 'var(--text-primary)' }}>{claude}</div>
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* Links */}
      <div style={{ display: 'flex', gap: '1rem' }}>
        <Link to="/marketplace-json" style={{ textDecoration: 'none' }}>
          <Button type="primary" className="cyber-btn" icon={<ChevronRight size={16} />}>
            VIEW MARKETPLACE.JSON
          </Button>
        </Link>
        <Link to="/" style={{ textDecoration: 'none' }}>
          <Button className="cyber-btn" icon={<ChevronRight size={16} />}>
            BROWSE SKILLS
          </Button>
        </Link>
      </div>
    </motion.div>
  );
};

export default ClaudeCodeGuide;
