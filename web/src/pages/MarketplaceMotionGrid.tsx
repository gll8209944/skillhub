import React from 'react';
import { Card, Tag, Badge } from 'antd';
import { Download } from 'lucide-react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';

export type MockSkillCard = {
  id: string;
  name: string;
  desc: string;
  dl: string;
  ver: string;
  tags: string[];
};

const containerVariants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  show: {
    opacity: 1,
    y: 0,
    transition: { type: 'spring' as const, stiffness: 300, damping: 24 },
  },
};

/** 与首页分离打包，首屏可先渲染静态结构再拉取 framer-motion chunk（SH-22） */
const MarketplaceMotionGrid: React.FC<{ skills: MockSkillCard[] }> = ({ skills }) => (
  <motion.div
    className="skill-grid"
    variants={containerVariants}
    initial="hidden"
    animate="show"
    style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(auto-fill, minmax(350px, 1fr))',
      gap: '1.5rem',
    }}
  >
    {skills.map((skill) => (
      <motion.div key={skill.id} variants={itemVariants}>
        <Link to={`/skills/${skill.id}`} style={{ textDecoration: 'none' }}>
          <Card
            className="cyber-border"
            bodyStyle={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', height: '100%', minHeight: '200px' }}
            style={{ height: '100%' }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1rem' }}>
              <h3 className="mono-heading" style={{ margin: 0, fontSize: '1.1rem', color: 'var(--accent-color)' }}>
                {skill.name}
              </h3>
              <Badge
                count={`v${skill.ver}`}
                style={{
                  backgroundColor: 'transparent',
                  color: 'var(--text-secondary)',
                  border: '1px solid var(--border-color)',
                  borderRadius: 0,
                  fontFamily: 'var(--font-mono)',
                }}
              />
            </div>

            <p style={{ color: 'var(--text-primary)', flex: 1, margin: '0 0 1.5rem 0', lineHeight: 1.6 }}>
              {skill.desc}
            </p>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 'auto' }}>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                {skill.tags.map((tag) => (
                  <Tag
                    key={tag}
                    style={{
                      cursor: 'pointer',
                      transition: 'all 0.2s',
                      background: tag === 'react' || tag === 'java' ? 'rgba(0, 240, 255, 0.1)' : 'transparent',
                    }}
                  >
                    #{tag}
                  </Tag>
                ))}
              </div>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.25rem',
                  color: 'var(--text-secondary)',
                  fontFamily: 'var(--font-mono)',
                  fontSize: '0.85rem',
                }}
              >
                <Download size={14} />
                {skill.dl}
              </div>
            </div>
          </Card>
        </Link>
      </motion.div>
    ))}
  </motion.div>
);

export default MarketplaceMotionGrid;
