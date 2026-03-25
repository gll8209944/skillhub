import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Button, Tag, Tabs, Tooltip, message, Select, Spin, Result } from 'antd';
import { Copy, Terminal, ArrowLeft, CheckCircle2, ChevronRight, Activity, Cpu, GitBranch, ChevronDown, Download } from 'lucide-react';
import { motion } from 'framer-motion';
import { AreaChart, Area, Tooltip as RechartsTooltip, ResponsiveContainer } from 'recharts';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useSkillDetail, useVersionDetail, useDependencyTree } from '../hooks/useSkills';
import type { DependencyTreeNode } from '../api/types';
import { fetchSkillPackageDownloadUrl } from '../api/client';
import { getAccessToken, signInRedirectWithTimeout } from '../auth/oidc-config';

/* ── Dependency tree recursive component ── */

const TreeNodeView: React.FC<{ node: DependencyTreeNode; depth?: number }> = ({ node, depth = 0 }) => {
  const [collapsed, setCollapsed] = useState(false);
  const allChildren = [
    ...(node.dependencies ?? []),
    ...(node.optional_dependencies ?? []),
  ];
  const hasChildren = allChildren.length > 0;

  return (
    <div style={{ paddingLeft: depth > 0 ? '1.5rem' : 0 }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: '0.5rem',
        padding: '0.4rem 0',
        borderLeft: depth > 0 ? '1px solid var(--border-color)' : 'none',
        paddingLeft: depth > 0 ? '1rem' : 0,
      }}>
        {hasChildren ? (
          <ChevronDown
            size={14}
            color="var(--accent-color)"
            style={{
              transform: collapsed ? 'rotate(-90deg)' : 'rotate(0deg)',
              transition: 'transform 0.2s',
              cursor: 'pointer',
            }}
            onClick={() => setCollapsed(!collapsed)}
          />
        ) : (
          <ChevronRight size={14} color="var(--accent-color)" />
        )}
        {depth > 0 ? (
          <Link
            to={`/skills/${encodeURIComponent(node.name)}`}
            style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', textDecoration: 'none' }}
          >
            {node.name}
          </Link>
        ) : (
          <span style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
            {node.name}
          </span>
        )}
        <span style={{ color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
          @{node.version}
        </span>
        {node.cycle && (
          <span style={{ color: '#ff5f56', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>[cycle]</span>
        )}
      </div>
      {hasChildren && !collapsed &&
        allChildren.map((child) => (
          <TreeNodeView key={`${child.name}@${child.version}`} node={child} depth={depth + 1} />
        ))
      }
    </div>
  );
};

/* ── Markdown code block component ── */

const CodeBlock: React.FC<React.HTMLAttributes<HTMLElement> & { className?: string; children?: React.ReactNode }> = ({
  className,
  children,
  ...rest
}) => {
  const isInline = !className;
  if (isInline) {
    return (
      <code
        style={{
          background: 'rgba(0,255,65,0.08)',
          color: 'var(--accent-color)',
          padding: '2px 6px',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.9em',
        }}
        {...rest}
      >
        {children}
      </code>
    );
  }
  return (
    <code
      className={className}
      style={{
        display: 'block',
        background: '#0a0a0a',
        border: '1px solid var(--border-color)',
        padding: '1rem',
        overflow: 'auto',
        fontFamily: 'var(--font-mono)',
        fontSize: '0.9rem',
        lineHeight: 1.6,
      }}
      {...rest}
    >
      {children}
    </code>
  );
};

/* ── Main component ── */

const SkillDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [copied, setCopied] = useState(false);
  const [selectedVersion, setSelectedVersion] = useState<string | undefined>(undefined);

  const { data: skill, isLoading, error } = useSkillDetail(id ?? '');

  const currentVersion = selectedVersion ?? skill?.latest_version ?? skill?.versions?.[0]?.version ?? '';

  const { data: versionDetail } = useVersionDetail(id ?? '', currentVersion);
  const { data: depsData, isLoading: depsLoading } = useDependencyTree(id ?? '', currentVersion);

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    message.success({ content: 'Copied to clipboard', style: { borderRadius: 0, fontFamily: 'var(--font-mono)' } });
    setTimeout(() => setCopied(false), 2000);
  };

  const getReadmeContent = () => {
    // 优先尝试从 Aikai.md 中提取对应的核心设计思想
    const skillName = skill?.name;
    let designThought = '';
    
    if (skillName && skillName === 'pipeline-orchestrator') designThought = '把“Skill 库”升级成“可执行流水线”';
    if (skillName && skillName === 'incose-se-traceability') designThought = '以INCOSE SEH v5和ISO 15288为理论根基，构建了一套7层文档结构模型（L0利益相关方 → L1用户故事 → L2系统需求 → L3子系统 → L4模块 → L5组件 → L6测试），实现从任意一条需求出发可以追溯到设计、实现和测试，反过来从任何一个模块出发也能追溯到它存在的理由。';
    if (skillName && skillName === 'se-workflow-master') designThought = '遵循NASA V模型的双向约束（左侧设计分解、右侧验证集成），构建了一个能够"自动诊断当前阶段并推进下一步"的SE流程引擎。核心理念是：系统工程不是一堆独立的文档，而是一条有严格前后依赖关系的流水线——PRD → 系统架构 → 子系统概要设计 → 模块详细设计 → 接口规范 → 测试设计 → 开发计划 → 代码实现。';
    if (skillName && skillName === 'tech-architecture-review') designThought = '以高级机器人软件架构师的视角，对技术方案进行多维度的结构化评审。核心理念是：评审不是走形式，而是基于第一性原理的深度审视——每个设计决策都要能回答"为什么这样做"而非"别人也这样做"。同时贯彻"大道至简"，新增抽象和文件数量本身就是需要挑战的成本。';
    if (skillName && skillName === 'prd-generator') designThought = '将PRD编写从"自由发挥"转变为"结构化引导"。通过预设的13个标准章节模板（执行摘要、问题陈述、用户画像、用户故事、成功指标等），强制每份需求文档覆盖完整的关键维度，避免遗漏。';
    if (skillName && skillName === 'doc-coauthoring') designThought = '将文档写作从"AI独自生成"转变为"人机协作共创"。核心理念是：高质量文档需要作者的领域知识与AI的结构化能力相结合，通过三阶段工作流实现"上下文收集→逐段打磨→读者测试"的闭环。';
    if (skillName && skillName === 'tech-stack-blueprint') designThought = '从 PRD 抽取约束，生成完整技术选型蓝图';
    if (skillName && skillName === 'dev-environment-bootstrap') designThought = '侦察技术栈、输出环境方案、逐步搭建并验收';
    if (skillName && skillName === 'execution-plans') designThought = '负责把实施计划拆成 Phase / Task / README 结构';
    if (skillName && skillName === 'api-design-principles') designThought = '以"开发者体验优先"为原则，系统化覆盖REST和GraphQL两大API范式的设计模式。核心理念是：API是产品的"接口契约"，其设计质量直接决定子系统间的耦合度和可维护性。';
    if (skillName && skillName === 'fullstack-developer') designThought = '以现代JavaScript/TypeScript技术栈为核心，提供从前端（React/Next.js）到后端（Node.js/Express）再到数据库（PostgreSQL/MongoDB）的完整架构参考模型。核心理念是：架构决策应该在设计阶段就确定，而不是在编码时临时决定。';
    if (skillName && skillName === 'vercel-composition-patterns') designThought = '解决前端组件在规模化过程中"布尔属性泛滥"的问题。核心理念是：通过组合（Composition）而非配置（Configuration）来实现组件的灵活性，使代码库在人类和AI Agent协作开发时都能保持可维护性。';
    if (skillName && skillName === 'vercel-react-best-practices') designThought = '来自Vercel工程团队的57条性能优化规则，按影响程度分为8个优先级层次（从CRITICAL到LOW）。核心理念是：性能优化不是事后补救，而是开发过程中的内建质量——每写一行代码都应该遵循性能模式。';
    if (skillName && skillName === 'building-native-ui') designThought = '以Expo Router为核心的移动端应用开发完整指南。核心理念是：遵循Apple Human Interface Guidelines，用原生组件和原生交互模式构建移动应用，而非将Web模式强行移植到移动端。';
    if (skillName && skillName === 'ui-ux-pro-max') designThought = '构建了一个可检索的"设计知识数据库"，包含50+设计风格、97种配色方案、57种字体搭配、99条UX准则、25种图表类型，覆盖9种技术栈。核心理念是：UI设计不是"凭感觉"，而是"有据可依"——通过结构化的设计系统推荐，将设计决策从主观判断转变为数据驱动。';
    if (skillName && skillName === 'executing-plans') designThought = '实现"人机协作"的分批执行模式。核心理念是：AI不应该一口气执行完所有任务然后扔给人看结果，而应该按批次执行、每批后停下来等待人工审核反馈，形成"执行→报告→反馈→继续"的闭环。';
    if (skillName && skillName === 'frontend-design') designThought = '解决AI生成界面"千篇一律"的问题。核心理念是：AI生成的前端不应该有"AI味"（紫色渐变+Inter字体+居中布局），而应该像专业设计师的作品——有明确的审美方向、独特的字体搭配、大胆的配色和精致的动效。';
    if (skillName && skillName === 'web-artifacts-builder') designThought = '为复杂的多组件Web应用提供从"初始化→开发→打包为单HTML"的完整工具链。核心理念是：将React + TypeScript + Vite + Tailwind + shadcn/ui的完整技术栈封装成一键可用的工作流，降低从零搭建复杂前端应用的门槛。';
    if (skillName && skillName === 'mcp-builder') designThought = '指导创建高质量的MCP（Model Context Protocol）服务，使LLM能够通过标准化工具调用外部API和服务。核心理念是：MCP服务的质量不在于代码多精巧，而在于它多好地帮助LLM完成真实任务——清晰的工具命名、可操作的错误信息、聚焦的返回数据。';
    if (skillName && skillName === 'phodal-auto-dev-test-gen') designThought = '基于 phodal/auto-dev 项目（GitHub 4k+ stars），将单元测试编写从"人工逐条编写"转变为"AI按规范批量生成"。核心理念是：测试应遵循 Arrange-Act-Assert 模式，覆盖构造函数、方法行为、异常处理、边界条件和集成点，确保测试独立、可重复、快速且命名清晰。';
    if (skillName && skillName === 'agent-browser') designThought = '为AI Agent提供"操作浏览器的手"。核心理念是：AI不仅能生成代码，还能像真实用户一样操作浏览器——导航页面、填写表单、点击按钮、截图比对、提取数据，从而实现真正的端到端自动化测试。';
    if (skillName && skillName === 'web-design-guidelines') designThought = '将UI审查从"主观评价"转变为"规则驱动的自动化检查"。核心理念是：每次审查前从源头（GitHub仓库）拉取最新规则集，确保审查标准始终与行业最佳实践同步，而不是依赖过时的本地规则。';
    if (skillName && skillName === 'ux-audit-runner') designThought = '将UX评估从"人工体验+主观感受"转变为"自动化执行用例+量化评分"。核心理念是：UX质量应该像代码质量一样可度量——通过自动驱动浏览器执行测试用例，每步截图取证，最终输出带量化评分和改进建议的Markdown报告。';
    if (skillName && skillName === 'webapp-testing') designThought = '提供基于Playwright的Web应用测试基础设施。核心理念是：测试脚本应该遵循"侦察→行动"模式——先等待页面加载完成并快照DOM发现可用选择器，再基于发现的选择器执行操作，而不是盲猜元素位置。';
    if (skillName && skillName === 'feature-ci-gate') designThought = '将"feature完成后的CI检查"从"手动跑脚本看结果"转变为"一键执行+结构化结果反馈"。核心理念是：CI门禁不只是"通过/失败"，更重要的是在失败时给出精确的失败阶段、失败命令、核心错误摘要和可执行修复建议。';
    if (skillName && skillName === 'code-reviewer') designThought = '提供一个标准化的代码审查流水线，同时支持本地变更（staged/working tree）和远程PR两种审查目标。核心理念是：代码审查不是"看一眼代码"，而是包含"准备→深度分析→结构化反馈→清理"的完整流程。';
    if (skillName && skillName === 'code-review-excellence') designThought = '将代码审查从"守门"转变为"知识共享"。核心理念是：审查的目标不是挑错，而是通过建设性的反馈来提升整个团队的代码质量和工程文化。好的反馈应该是具体的、教育性的、聚焦代码而非个人的、有优先级的。';
    if (skillName && skillName === 'pr-creator') designThought = '将PR创建从"随意提交"转变为"标准化流程"。核心理念是：PR是代码进入主干的唯一入口，其质量直接决定代码库的可追溯性和协作效率。每个PR必须遵循仓库既定的模板和规范。';
    if (skillName && skillName === 'technical-launch-planner') designThought = '为技术型产品（开发者工具、API、SDK）提供完整的发布规划框架。核心理念是：发布不是"上线那一天"的事，而是一个跨越12-16周、涵盖规划→构建→准备→发布→复盘五个阶段的系统工程。';
    if (skillName && skillName === 'git-feature-commit') designThought = '将Git提交从"写个message就push"转变为"按feature组织提交+同步更新CHANGELOG"的标准化流程。核心理念是：提交历史本身就是项目的"审计日志"，每次提交都应该按特性分组、遵循Conventional Commits规范、并自动同步变更记录。';
    if (skillName && skillName === 'docx') designThought = '将Word文档操作封装为"解包XML→编辑→重新打包"的原子化流程。核心理念是：.docx本质是XML的ZIP归档，AI可以直接操作底层XML来实现精确的格式控制，包括修订跟踪、批注、目录、页眉页脚等高级功能。';
    if (skillName && skillName === 'xlsx') designThought = '强调"用Excel公式而非Python计算"。核心理念是：表格应该保持动态可更新——所有计算必须用Excel公式（=SUM、=AVERAGE等），而不是在Python中算好结果硬编码写入，确保交付的表格在源数据变更后仍能自动重算。';
    if (skillName && skillName === 'pptx') designThought = '在自动化生成与设计品质之间取得平衡。核心理念是：AI生成的PPT不应该是"白底黑字+项目符号"，而应该具备设计感——配色方案、字体搭配、布局变化、视觉层次，同时必须经过内容QA和视觉QA双重验证。';
    if (skillName && skillName === 'pdf') designThought = '提供PDF全生命周期的操作能力——从读取/提取（pdfplumber）到创建（reportlab）到合并/拆分/加密（pypdf）再到OCR（pytesseract）。';
    if (skillName && skillName === 'internal-comms') designThought = '按公司惯用格式自动生成内部沟通文档。核心理念是：内部沟通有固定的格式套路（3P更新、周报、FAQ等），AI可以根据模板快速生成符合组织文化和格式要求的沟通内容。';
    if (skillName && skillName === 'canvas-design') designThought = '先创建"设计哲学"（4-6段美学宣言），再用代码在画布上实现——强调艺术品级别的工匠精神，偏形式/空间/色彩表达，文字极少。';
    if (skillName && skillName === 'algorithmic-art') designThought = '用p5.js创建可交互的参数化生成艺术（流场、粒子系统、噪声场等），支持种子随机复现和参数调节。';
    if (skillName && skillName === 'brand-guidelines') designThought = '将Anthropic官方品牌配色（#141413/#faf9f5/#d97757）和字体（Poppins/Lora）统一应用到任何成果物。';
    if (skillName && skillName === 'theme-factory') designThought = '提供10套预设专业主题（Ocean Depths、Forest Canopy等），可一键应用到PPT/文档/页面。';
    if (skillName && skillName === 'slack-gif-creator') designThought = '在Slack尺寸约束（128×128 emoji / 480×480消息）内创建优化的动画GIF。';
    if (skillName && skillName === 'skill-creator') designThought = '为"创建Skill"这件事本身提供方法论。核心理念是：Skill是AI Agent的"入职指南"，好的Skill应该在"简洁"与"完整"之间找到平衡——上下文窗口是公有资源，每一行指令都必须证明其存在的必要性。';
    if (skillName && skillName === 'template') designThought = '提供一个最小可编辑的 Skill 初始骨架。核心理念是：不是每次都从空白开始写 Skill，而是先有一个统一的元数据和正文模板，再按场景逐步填充。';
    if (skillName && skillName === 'se-doc-gen-and-review') designThought = '需求拆解→文档生成→架构评审→修改→再评审';
    if (skillName && skillName === 'integration-test-runner') designThought = '执行 Sprint 联调、后前端启动、链路验证、生成总结';
    if (skillName && skillName === 'claude-api') designThought = '指导构建基于 Claude API / SDK 的应用';

    if (designThought) {
      return `## 核心设计思想\n\n${designThought}`;
    }

    return (versionDetail?.skill_meta?.readme as string) ?? skill?.description ?? '';
  };

  const readmeContent = getReadmeContent();

  const pypiIndexUrl = import.meta.env.VITE_PYPI_INDEX_URL || `${window.location.protocol}//${window.location.hostname}:8099/simple/`;
  const trustedHost = window.location.hostname;
  const cliInstallCmd = `pip install skillhub-cli -i ${pypiIndexUrl} --trusted-host ${trustedHost}`;

  const skillRef = `${id ?? ''}${currentVersion ? `@${currentVersion}` : ''}`;
  const installCmdUnix = `skillhub install ${skillRef}`;
  const installCmdWin = `python -m skillhub_cli install ${skillRef}`;

  const [showCliSetup, setShowCliSetup] = useState(false);
  const [platform, setPlatform] = useState<'unix' | 'win'>('unix');
  const [pkgDownloading, setPkgDownloading] = useState(false);
  const installCmd = platform === 'win' ? installCmdWin : installCmdUnix;

  const handleDownloadPackage = async () => {
    const name = id ?? '';
    if (!name || !currentVersion) return;
    const token = await getAccessToken();
    if (!token) {
      message.info({
        content: '下载 Skill 包需要先登录',
        style: { borderRadius: 0, fontFamily: 'var(--font-mono)' },
      });
      try {
        await signInRedirectWithTimeout();
      } catch (e: unknown) {
        const text = e instanceof Error ? e.message : String(e);
        message.error({
          content: `无法跳转登录：${text}`,
          style: { borderRadius: 0, fontFamily: 'var(--font-mono)' },
        });
      }
      return;
    }
    setPkgDownloading(true);
    try {
      const { download_url } = await fetchSkillPackageDownloadUrl(name, currentVersion);
      window.open(download_url, '_blank', 'noopener,noreferrer');
      message.success({
        content: '已打开下载链接；若未开始下载，请检查浏览器是否拦截弹出窗口',
        style: { borderRadius: 0, fontFamily: 'var(--font-mono)' },
      });
    } catch (e) {
      message.error({
        content: (e as Error)?.message ?? '获取下载链接失败',
        style: { borderRadius: 0, fontFamily: 'var(--font-mono)' },
      });
    } finally {
      setPkgDownloading(false);
    }
  };

  const deps = versionDetail?.dependencies ?? [];

  const chartData = [
    { day: '01', downloads: Math.round((skill?.download_count ?? 0) * 0.1) },
    { day: '05', downloads: Math.round((skill?.download_count ?? 0) * 0.25) },
    { day: '10', downloads: Math.round((skill?.download_count ?? 0) * 0.4) },
    { day: '15', downloads: Math.round((skill?.download_count ?? 0) * 0.35) },
    { day: '20', downloads: Math.round((skill?.download_count ?? 0) * 0.55) },
    { day: '25', downloads: Math.round((skill?.download_count ?? 0) * 0.75) },
    { day: '30', downloads: skill?.download_count ?? 0 },
  ];

  const fileSizeDisplay = versionDetail
    ? versionDetail.file_size < 1024
      ? `${versionDetail.file_size} B`
      : `${(versionDetail.file_size / 1024).toFixed(1)} KB`
    : '—';

  const publishedAgo = (() => {
    const raw = versionDetail?.published_at ?? skill?.updated_at;
    if (!raw) return '—';
    const diff = Date.now() - new Date(raw).getTime();
    const days = Math.floor(diff / 86_400_000);
    if (days < 1) return 'today';
    if (days === 1) return '1 day ago';
    return `${days} days ago`;
  })();

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '60vh' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (error || !skill) {
    return (
      <div className="content-area" style={{ maxWidth: '1200px' }}>
        <Result
          status="404"
          title={<span style={{ color: 'var(--text-primary)' }}>SKILL NOT FOUND</span>}
          subTitle={<span style={{ color: 'var(--text-secondary)' }}>{`"${id}" does not exist or has been removed.`}</span>}
          extra={<Link to="/"><Button type="primary" className="cyber-btn">BACK TO MARKETPLACE</Button></Link>}
        />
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
        <div style={{
          color: 'var(--text-secondary)',
          fontFamily: 'var(--font-mono)',
          fontSize: '0.9rem',
          display: 'flex',
          alignItems: 'center',
          gap: '0.5rem',
        }}>
          <Link to="/" style={{ color: 'var(--text-secondary)', textDecoration: 'none' }}>
            <ArrowLeft size={16} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
            HOME
          </Link>
          <span style={{ color: 'var(--border-color)' }}>/</span>
          <Link
            to={`/?tags=${encodeURIComponent(skill.category || skill.tags?.[0] || '')}`}
            style={{ color: 'var(--text-secondary)', textDecoration: 'none' }}
          >
            {(skill.category || skill.tags?.[0] || 'ALL').toUpperCase()}
          </Link>
          <span style={{ color: 'var(--border-color)' }}>/</span>
          <span style={{ color: 'var(--accent-color)' }}>{skill.name.toUpperCase()}</span>
        </div>
      </div>

      <div style={{ display: 'flex', gap: '3rem', flexWrap: 'wrap' }}>
        {/* Left Column - 70% */}
        <div style={{ flex: '1 1 65%', minWidth: '0' }}>
          <div style={{ marginBottom: '3rem', paddingBottom: '2rem', borderBottom: '1px solid var(--border-color)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
              <h1 className="display-heading" style={{ margin: 0, fontSize: '2.5rem', color: 'var(--accent-color)' }}>
                {skill.name}
              </h1>
              {/* Version selector */}
              {skill.versions.length > 0 && (
                <Select
                  value={currentVersion}
                  onChange={setSelectedVersion}
                  style={{ minWidth: 120 }}
                  options={skill.versions.map((v) => ({ label: `v${v.version}`, value: v.version }))}
                  popupClassName="cyber-select-popup"
                />
              )}
            </div>
            <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', margin: '0 0 1rem 0' }}>
              {skill.description}
            </p>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              {skill.tags.map((tag) => (
                <Link key={tag} to={`/?tags=${encodeURIComponent(tag)}`} style={{ textDecoration: 'none' }}>
                  <Tag style={{ cursor: 'pointer', fontSize: '0.85rem', padding: '2px 8px' }}>{tag}</Tag>
                </Link>
              ))}
            </div>
          </div>

          <Tabs
            defaultActiveKey="readme"
            className="cyber-tabs"
            items={[
              {
                key: 'readme',
                label: <span className="mono-heading">README.md</span>,
                children: (
                  <div className="markdown-body" style={{
                    background: 'var(--panel-bg)',
                    padding: '2rem',
                    border: '1px solid var(--border-color)',
                    fontSize: '1.05rem',
                    color: 'var(--text-primary)',
                  }}>
                    {readmeContent ? (
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        components={{ code: CodeBlock as never }}
                      >
                        {readmeContent}
                      </ReactMarkdown>
                    ) : (
                      <p style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>No README available.</p>
                    )}
                  </div>
                ),
              },
              {
                key: 'versions',
                label: <span className="mono-heading">VERSIONS ({skill.versions.length})</span>,
                children: (
                  <div style={{ background: 'var(--panel-bg)', padding: '2rem', border: '1px solid var(--border-color)' }}>
                    {skill.versions.length === 0 ? (
                      <p style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>No versions published yet.</p>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                        {skill.versions.map((ver, i) => (
                          <div
                            key={ver.version}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: '2rem',
                              paddingBottom: '1rem',
                              borderBottom: i !== skill.versions.length - 1 ? '1px solid var(--border-color)' : 'none',
                              cursor: 'pointer',
                              opacity: ver.version === currentVersion ? 1 : 0.7,
                            }}
                            onClick={() => setSelectedVersion(ver.version)}
                          >
                            <Tag
                              color={ver.version === currentVersion ? 'var(--accent-color)' : undefined}
                              style={{
                                fontSize: '1rem',
                                padding: '4px 8px',
                                color: ver.version === currentVersion ? '#000' : 'var(--text-primary)',
                              }}
                            >
                              v{ver.version}
                            </Tag>
                            <div style={{ flex: 1, fontFamily: 'var(--font-mono)' }}>
                              {ver.changelog || '—'}
                            </div>
                            <div style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                              {ver.published_at ? new Date(ver.published_at).toLocaleDateString() : '—'}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ),
              },
              {
                key: 'deps',
                label: (
                  <span className="mono-heading" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <GitBranch size={14} /> DEPENDENCIES ({deps.length})
                  </span>
                ),
                children: (
                  <div style={{ background: 'var(--panel-bg)', padding: '2rem', border: '1px solid var(--border-color)' }}>
                    {deps.length === 0 ? (
                      <p style={{ color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>No dependencies.</p>
                    ) : (
                      <>
                        {/* Flat dependency list */}
                        <ul style={{
                          listStyle: 'none',
                          padding: 0,
                          margin: '0 0 2rem 0',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '0.75rem',
                          fontFamily: 'var(--font-mono)',
                        }}>
                          {deps.map((dep) => (
                            <li key={dep.name} style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                              <ChevronRight size={16} color="var(--accent-color)" />
                              <Link
                                to={`/skills/${encodeURIComponent(dep.name)}`}
                                style={{ color: 'var(--text-primary)', textDecoration: 'none' }}
                              >
                                {dep.name}
                              </Link>
                              <span style={{ color: 'var(--text-secondary)' }}>{dep.version_constraint}</span>
                              {dep.optional && (
                                <Tag style={{ fontSize: '0.75rem', padding: '0 4px' }}>optional</Tag>
                              )}
                            </li>
                          ))}
                        </ul>

                        {/* Dependency tree visualization */}
                        <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '1.5rem' }}>
                          <h4 className="mono-heading" style={{ margin: '0 0 1rem 0', fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <GitBranch size={14} /> DEPENDENCY TREE
                          </h4>
                          {depsLoading ? (
                            <Spin size="small" />
                          ) : depsData?.tree ? (
                            <TreeNodeView node={depsData.tree} />
                          ) : (
                            <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                              Tree data not available for this version.
                            </p>
                          )}
                        </div>
                      </>
                    )}
                  </div>
                ),
              },
            ]}
          />
        </div>

        {/* Right Column - 30% */}
        <div style={{ flex: '1 1 30%', minWidth: '300px', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>

          {/* Install Box */}
          <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '1.5rem' }}>
            <div style={{ margin: '0 0 1rem 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <h3 className="mono-heading" style={{ margin: 0, fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Terminal size={18} /> INSTALL
              </h3>
              <div style={{ display: 'flex', gap: 0, border: '1px solid var(--border-color)', borderRadius: '4px', overflow: 'hidden' }}>
                {(['unix', 'win'] as const).map((p) => (
                  <button
                    key={p}
                    onClick={() => setPlatform(p)}
                    style={{
                      padding: '2px 10px', fontSize: '0.7rem', fontFamily: 'var(--font-mono)',
                      background: platform === p ? 'var(--accent-color)' : 'transparent',
                      color: platform === p ? '#000' : 'var(--text-secondary)',
                      border: 'none', cursor: 'pointer',
                    }}
                  >
                    {p === 'unix' ? 'macOS / Linux' : 'Windows'}
                  </button>
                ))}
              </div>
            </div>

            {/* Step 1: CLI setup (collapsible) */}
            <div
              style={{ marginBottom: '1rem', cursor: 'pointer' }}
              onClick={() => setShowCliSetup(!showCliSetup)}
            >
              <div style={{
                display: 'flex', alignItems: 'center', gap: '0.5rem',
                fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--text-secondary)',
              }}>
                <ChevronDown
                  size={14}
                  style={{ transform: showCliSetup ? 'rotate(0deg)' : 'rotate(-90deg)', transition: 'transform 0.2s' }}
                />
                <span>STEP 1 &mdash; Install CLI</span>
                <span style={{ fontSize: '0.7rem', color: '#555' }}>(first-time setup)</span>
              </div>
            </div>
            {showCliSetup && (
              <div style={{
                background: '#000', border: '1px solid #333', borderRadius: '4px',
                overflow: 'hidden', marginBottom: '1rem',
              }}>
                <div style={{
                  padding: '0.75rem 1rem',
                  display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start',
                  fontFamily: 'var(--font-mono)', fontSize: '0.85rem',
                  color: '#00ff41', textShadow: '0 0 5px rgba(0, 255, 65, 0.3)',
                }}>
                  <span style={{ wordBreak: 'break-all', lineHeight: 1.6 }}>
                    <span style={{ color: '#888', marginRight: '8px' }}>$</span>
                    {cliInstallCmd}
                  </span>
                  <Tooltip title="Copy command">
                    <Button
                      type="text"
                      size="small"
                      icon={<Copy size={14} color="var(--text-secondary)" />}
                      onClick={(e) => { e.stopPropagation(); handleCopy(cliInstallCmd); }}
                      style={{ flexShrink: 0, marginLeft: '0.5rem' }}
                    />
                  </Tooltip>
                </div>
              </div>
            )}

            {/* Step 2: Install skill */}
            <div style={{
              fontFamily: 'var(--font-mono)', fontSize: '0.8rem', color: 'var(--text-secondary)',
              marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem',
            }}>
              <span>{showCliSetup ? 'STEP 2 \u2014 Install this skill' : ''}</span>
            </div>
            <div style={{
              background: '#000', border: '1px solid #333', borderRadius: '4px', overflow: 'hidden',
            }}>
              <div style={{
                background: '#111', padding: '4px 12px', borderBottom: '1px solid #333',
                display: 'flex', gap: '6px', alignItems: 'center',
              }}>
                <div style={{ width: 10, height: 10, borderRadius: '50%', background: '#ff5f56' }} />
                <div style={{ width: 10, height: 10, borderRadius: '50%', background: '#ffbd2e' }} />
                <div style={{ width: 10, height: 10, borderRadius: '50%', background: '#27c93f' }} />
                <span style={{ marginLeft: '10px', fontSize: '0.75rem', color: '#555', fontFamily: 'var(--font-mono)' }}>terminal</span>
              </div>
              <div style={{
                padding: '0.75rem 1rem',
                display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start',
                fontFamily: 'var(--font-mono)', fontSize: '0.85rem',
                color: '#00ff41', textShadow: '0 0 5px rgba(0, 255, 65, 0.3)',
              }}>
                <span style={{ wordBreak: 'break-all', lineHeight: 1.6 }}>
                  <span style={{ color: '#888', marginRight: '8px' }}>$</span>
                  {installCmd}
                </span>
                <Tooltip title="Copy command">
                  <Button
                    type="text"
                    size="small"
                    icon={copied ? <CheckCircle2 size={16} color="#00ff41" /> : <Copy size={16} color="var(--text-secondary)" />}
                    onClick={() => handleCopy(installCmd)}
                    style={{ flexShrink: 0, marginLeft: '0.5rem' }}
                  />
                </Tooltip>
              </div>
            </div>

            <div style={{ marginTop: '1rem' }}>
              <Button
                type="default"
                block
                className="cyber-btn"
                icon={<Download size={16} />}
                loading={pkgDownloading}
                disabled={!currentVersion}
                onClick={() => void handleDownloadPackage()}
                style={{ fontFamily: 'var(--font-mono)' }}
              >
                下载压缩包 (.tar.gz){currentVersion ? ` · v${currentVersion}` : ''}
              </Button>
              <p style={{
                margin: '0.5rem 0 0 0',
                fontSize: '0.7rem',
                color: 'var(--text-muted)',
                fontFamily: 'var(--font-mono)',
                lineHeight: 1.5,
              }}>
                使用当前所选版本的发布包直链（预签名 URL），保存到本地后可用 CLI 发布或手动解压。
              </p>
            </div>

            <div style={{ marginTop: '1.5rem', paddingTop: '1.5rem', borderTop: '1px solid var(--border-color)' }}>
              <h4 className="mono-heading" style={{ margin: '0 0 1rem 0', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>COMPATIBILITY</h4>
              <div style={{ display: 'flex', gap: '1rem' }}>
                <Tag icon={<Terminal size={14} />} style={{ padding: '4px 8px', fontSize: '0.9rem' }}>Cursor &gt;=0.40</Tag>
                <Tag icon={<Cpu size={14} />} style={{ padding: '4px 8px', fontSize: '0.9rem' }}>Claude Code &gt;=1.0</Tag>
              </div>
            </div>
          </div>

          {/* Stats Box */}
          <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '1.5rem' }}>
            <h3 className="mono-heading" style={{ margin: '0 0 1rem 0', fontSize: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Activity size={18} /> DOWNLOAD TREND
            </h3>
            <div style={{ height: '150px', width: '100%', marginTop: '1rem' }}>
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="colorDl" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="var(--accent-color)" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="var(--accent-color)" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <RechartsTooltip
                    contentStyle={{ backgroundColor: '#0A0A0A', border: '1px solid #222', borderRadius: 0, fontFamily: 'var(--font-mono)' }}
                    itemStyle={{ color: 'var(--accent-color)' }}
                  />
                  <Area type="monotone" dataKey="downloads" stroke="var(--accent-color)" fillOpacity={1} fill="url(#colorDl)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1rem', fontFamily: 'var(--font-mono)' }}>
              <span style={{ color: 'var(--text-secondary)' }}>TOTAL</span>
              <span style={{ fontSize: '1.2rem', color: 'var(--text-primary)' }}>
                {(skill.download_count ?? 0).toLocaleString()}
              </span>
            </div>
          </div>

          {/* Meta Info */}
          <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', padding: '1.5rem' }}>
            <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '1rem', fontFamily: 'var(--font-mono)', fontSize: '0.9rem' }}>
              <li style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>NAMESPACE</span>
                <span style={{ color: 'var(--text-primary)' }}>{skill.namespace}</span>
              </li>
              <li style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>LATEST</span>
                <span style={{ color: 'var(--text-primary)' }}>{skill.latest_version ?? '—'}</span>
              </li>
              <li style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>PUBLISHED</span>
                <span style={{ color: 'var(--text-primary)' }}>{publishedAgo}</span>
              </li>
              <li style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>SIZE</span>
                <span style={{ color: 'var(--text-primary)' }}>{fileSizeDisplay}</span>
              </li>
            </ul>
          </div>

        </div>
      </div>
    </motion.div>
  );
};

export default SkillDetail;
