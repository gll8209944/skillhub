import React, { useState } from 'react';
import { Outlet, Link, useSearchParams } from 'react-router-dom';
import { Input, Button, Avatar, Dropdown, message } from 'antd';
import { Search, Terminal, LogIn, LogOut, User } from 'lucide-react';
import { useAuth } from 'react-oidc-context';
import { signInRedirectWithTimeout } from '../auth/oidc-config';

const AppLayout: React.FC = () => {
  const auth = useAuth();
  const [loginRedirecting, setLoginRedirecting] = useState(false);
  const [searchParams, setSearchParams] = useSearchParams();
  const query = searchParams.get('q') ?? '';

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    if (val) {
      setSearchParams({ q: val });
    } else {
      setSearchParams({});
    }
  };

  const handleLogin = () => {
    // 勿用 auth.isLoading 作为 Button loading：OIDC 拉元数据卡住时 isLoading 长期为 true，
    // Ant Design Button 在 loading 时会禁用点击，表现为「点登录没反应」。
    setLoginRedirecting(true);
    void signInRedirectWithTimeout()
      .catch((err: unknown) => {
        const text = err instanceof Error ? err.message : String(err);
        message.error({
          content: `无法跳转登录：${text}`,
          style: { borderRadius: 0, fontFamily: 'var(--font-mono)' },
        });
      })
      .finally(() => {
        setLoginRedirecting(false);
      });
  };

  const handleLogout = () => {
    auth.signoutRedirect();
  };

  const user = auth.user;
  const username = user?.profile?.preferred_username ?? user?.profile?.name ?? '';
  const roles = (user?.profile as Record<string, unknown>)?.realm_access as
    | { roles?: string[] }
    | undefined;
  const primaryRole = roles?.roles?.find((r) => r !== 'VIEWER') ?? roles?.roles?.[0] ?? '';

  return (
    <div className="app-container">
      <header className="app-header">
        <Link to="/" style={{ textDecoration: 'none', color: 'inherit', display: 'flex', alignItems: 'center', gap: '12px', width: '260px' }}>
          <div style={{ background: 'var(--accent-color)', color: '#000', padding: '4px 8px', display: 'flex', alignItems: 'center' }}>
            <Terminal size={20} strokeWidth={2.5} />
          </div>
          <span className="display-heading" style={{ fontSize: '1.4rem', color: 'var(--text-primary)' }}>
            SKILLHUB<span className="cursor-blink"></span>
          </span>
        </Link>
        
        <div style={{ flex: 1, padding: '0 40px', maxWidth: '800px', margin: '0 auto' }}>
          <Input 
            size="large" 
            placeholder="Search skills by name, tag, or command..." 
            prefix={<Search size={18} color="var(--accent-color)" />}
            value={query}
            onChange={handleSearchChange}
            allowClear
            style={{ 
              backgroundColor: 'rgba(10, 10, 10, 0.8)', 
              borderColor: 'var(--border-color)',
              color: 'var(--accent-color)'
            }}
          />
        </div>
        
        <div style={{ display: 'flex', gap: '16px', alignItems: 'center', width: '260px', justifyContent: 'flex-end' }}>
          <Link to="/my-skills" style={{ color: 'var(--accent-color)', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
            MY SKILLS
          </Link>
          <Link to="/stats" style={{ color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
            STATS
          </Link>
          <a
            href="https://jet-laborer-9d2.notion.site/SkillHub-v1-3-32ca440033e1810a9b72ffcd29c88490"
            target="_blank"
            rel="noopener noreferrer"
            style={{ color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', fontSize: '0.75rem', textDecoration: 'none' }}
          >
            DOCS
          </a>

          {auth.isAuthenticated && user ? (
            <Dropdown
              menu={{
                items: [
                  {
                    key: 'role',
                    label: (
                      <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                        {primaryRole}
                      </span>
                    ),
                    disabled: true,
                  },
                  { type: 'divider' },
                  {
                    key: 'logout',
                    icon: <LogOut size={14} />,
                    label: 'LOGOUT',
                    onClick: handleLogout,
                  },
                ],
              }}
              placement="bottomRight"
            >
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  cursor: 'pointer',
                  padding: '4px 12px',
                  border: '1px solid var(--border-color)',
                  transition: 'border-color 0.2s',
                }}
              >
                <Avatar
                  size={28}
                  icon={<User size={16} />}
                  style={{ backgroundColor: 'var(--accent-color)', color: '#000' }}
                />
                <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.85rem', color: 'var(--text-primary)' }}>
                  {username.toUpperCase()}
                </span>
              </div>
            </Dropdown>
          ) : (
            <Button
              type="primary"
              icon={<LogIn size={16} />}
              className="cyber-btn"
              onClick={handleLogin}
              loading={loginRedirecting}
            >
              LOGIN
            </Button>
          )}
        </div>
      </header>

      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
};

export default AppLayout;
