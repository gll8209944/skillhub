import React, { useState } from "react";
import { Card, Tag, Badge, Spin, Empty, Button, Pagination, message } from "antd";
import { Link } from "react-router-dom";
import { useAuth } from "react-oidc-context";
import { BarChart3, Terminal } from "lucide-react";
import { motion } from "framer-motion";
import { useSkillList } from "../hooks/useSkills";
import { signInRedirectWithTimeout } from "../auth/oidc-config";

function formatDownloads(n: number): string {
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return String(n);
}

const MySkills: React.FC = () => {
  const auth = useAuth();
  const [page, setPage] = useState(1);
  const pageSize = 12;

  const { data, isLoading, isError, error } = useSkillList(
    {
      owner: "me",
      page,
      size: pageSize,
      sort: "updated",
      order: "desc",
    },
    { enabled: auth.isAuthenticated },
  );

  if (!auth.isAuthenticated) {
    return (
      <div style={{ padding: "48px 24px", maxWidth: 720, margin: "0 auto" }}>
        <Empty
          description="请登录后查看你发布的 Skill"
          image={Empty.PRESENTED_IMAGE_SIMPLE}
        >
          <Button
            type="primary"
            className="cyber-btn"
            onClick={() => {
              void signInRedirectWithTimeout().catch((err: unknown) => {
                const text = err instanceof Error ? err.message : String(err);
                message.error({
                  content: `无法跳转登录：${text}`,
                  style: { borderRadius: 0, fontFamily: "var(--font-mono)" },
                });
              });
            }}
          >
            登录
          </Button>
        </Empty>
      </div>
    );
  }

  if (isError) {
    return (
      <div style={{ padding: 48, color: "var(--error-color, #ff4d4f)" }}>
        {(error as Error)?.message ?? "加载失败"}
      </div>
    );
  }

  const skills = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = data?.pages ?? 0;

  return (
    <div style={{ padding: "24px 32px", maxWidth: 1200, margin: "0 auto" }}>
      <div
        style={{
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: 16,
          marginBottom: 28,
          flexWrap: "wrap",
        }}
      >
        <div>
          <h1 className="display-heading" style={{ fontSize: "1.75rem", marginBottom: 8 }}>
            我的 Skill
          </h1>
          <p style={{ color: "var(--text-secondary)", margin: 0, fontFamily: "var(--font-mono)" }}>
            展示当前账号在 SkillHub 上发布的技能包
          </p>
        </div>
        <Link to="/stats">
          <Button type="default" icon={<BarChart3 size={16} />} style={{ borderColor: "var(--accent-color)", color: "var(--accent-color)" }}>
            下载趋势与统计
          </Button>
        </Link>
      </div>

      {isLoading ? (
        <div style={{ textAlign: "center", padding: 80 }}>
          <Spin size="large" />
        </div>
      ) : skills.length === 0 ? (
        <Empty
          description="你还没有发布过 Skill"
          image={Empty.PRESENTED_IMAGE_SIMPLE}
        >
          <p style={{ color: "var(--text-secondary)", maxWidth: 420, margin: "0 auto 16px" }}>
            在 CLI 或后续流程中创建并发布后，将在此显示。也可前往市集浏览公开 Skill。
          </p>
          <Link to="/">
            <Button type="primary" className="cyber-btn">
              去市集
            </Button>
          </Link>
        </Empty>
      ) : (
        <>
          <motion.div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))",
              gap: 20,
            }}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
          >
            {skills.map((s) => (
              <motion.div key={s.name} layout>
                <Link to={`/skills/${encodeURIComponent(s.name)}`} style={{ textDecoration: "none", color: "inherit" }}>
                  <Card
                    hoverable
                    styles={{ body: { padding: 18 } }}
                    style={{
                      background: "rgba(10,10,10,0.85)",
                      borderColor: "var(--border-color)",
                      height: "100%",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                        <Terminal size={18} color="var(--accent-color)" />
                        <span
                          className="display-heading"
                          style={{ fontSize: "1rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
                        >
                          {s.display_name || s.name}
                        </span>
                      </div>
                      <Badge count={formatDownloads(s.download_count)} showZero style={{ backgroundColor: "var(--accent-color)", color: "#000" }} />
                    </div>
                    <div style={{ marginTop: 10, fontSize: "0.8rem", color: "var(--text-secondary)", fontFamily: "var(--font-mono)" }}>
                      {s.name}
                    </div>
                    <p style={{ marginTop: 10, fontSize: "0.85rem", color: "var(--text-secondary)", minHeight: 40, lineHeight: 1.45 }}>
                      {s.description || "—"}
                    </p>
                    <div style={{ marginTop: 12, display: "flex", flexWrap: "wrap", gap: 6 }}>
                      {s.tags.slice(0, 5).map((t) => (
                        <Tag key={t} style={{ margin: 0 }}>
                          {t}
                        </Tag>
                      ))}
                    </div>
                    {s.latest_version && (
                      <div style={{ marginTop: 10, fontSize: "0.75rem", color: "var(--accent-color)" }}>
                        v{s.latest_version}
                      </div>
                    )}
                  </Card>
                </Link>
              </motion.div>
            ))}
          </motion.div>
          {totalPages > 1 && (
            <div style={{ marginTop: 32, display: "flex", justifyContent: "center" }}>
              <Pagination
                current={page}
                pageSize={pageSize}
                total={total}
                onChange={setPage}
                showSizeChanger={false}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
};

export default MySkills;
