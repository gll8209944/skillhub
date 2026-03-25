#!/usr/bin/env python3
"""Generate SkillHub publish-ready packages for all 46 Cursor Skills.

Usage:
    python scripts/generate-skillhub-packages.py [--project-root PATH] [--output-dir OUTPUT_DIR]

    从 Cursor Skills 生成发布包时，通常将 --project-root 指向含 `.cursor/skills` 的项目（例如 AMR 平台仓库根目录）。

For each skill this script:
  1. Resolves the SKILL.md source (project-level first, then user-level)
  2. Generates skill.json from the SKILL_REGISTRY mapping
  3. Copies SKILL.md + skill.json into a wave-ordered output directory
  4. Optionally generates a batch-publish.sh script

Output structure:
    OUTPUT_DIR/
    ├── wave1/
    │   ├── agent-browser/
    │   │   ├── skill.json
    │   │   └── SKILL.md
    │   └── ...
    ├── wave2/
    │   └── ...
    ├── wave3/
    │   └── ...
    └── batch-publish.sh
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

AUTHOR = "guolinlin"

PROJECT_SKILLS_DIR = Path(".cursor/skills")
USER_SKILLS_DIR = Path.home() / ".cursor" / "skills"


@dataclass
class SkillMeta:
    name: str
    display_name: str
    category: str
    description: str
    keywords: list[str] = field(default_factory=list)
    dependencies: list[dict] = field(default_factory=list)
    platforms: list[str] = field(default_factory=lambda: ["cursor", "claude-code"])
    wave: int = 1


SKILL_REGISTRY: dict[str, SkillMeta] = {
    # ── 流程与编排 ──
    "pipeline-orchestrator": SkillMeta(
        name="pipeline-orchestrator",
        display_name="全流程编排器 Pipeline Orchestrator",
        category="流程与编排",
        description="标准化AI开发流水线编排器，自动探测项目状态，驱动P1→P8全生命周期，支持断点续跑与Gate门禁检查。",
        keywords=["orchestrator", "ipd-full-cycle", "pipeline", "automation", "gate-check", "se-workflow"],
        dependencies=[
            {"name": "incose-se-traceability", "version": ">=1.0.0", "optional": False},
            {"name": "se-workflow-master", "version": ">=1.0.0", "optional": False},
            {"name": "execution-plans", "version": ">=1.0.0", "optional": False},
            {"name": "tech-architecture-review", "version": ">=1.0.0", "optional": True},
            {"name": "integration-test-runner", "version": ">=1.0.0", "optional": True},
            {"name": "code-reviewer", "version": ">=1.0.0", "optional": True},
            {"name": "git-feature-commit", "version": ">=1.0.0", "optional": True},
            {"name": "pr-creator", "version": ">=1.0.0", "optional": True},
        ],
        wave=3,
    ),

    "execution-plans": SkillMeta(
        name="execution-plans",
        display_name="实施计划编排 Execution Plans",
        category="流程与编排",
        description="将项目实施计划拆解为Phase/Sprint/Task多层结构，含验收标准、DDD/Clean Architecture集成与看板管理。",
        keywords=["planning", "task-board", "sprint", "ddd", "clean-architecture"],
    ),
    "executing-plans": SkillMeta(
        name="executing-plans",
        display_name="计划执行引擎 Executing Plans",
        category="流程与编排",
        description="分批执行实施计划，每批3个任务后暂停等待人工审核反馈，形成执行→报告→反馈→继续的闭环。",
        keywords=["execution", "batch-review", "human-in-loop"],
    ),

    "incose-se-traceability": SkillMeta(
        name="incose-se-traceability",
        display_name="INCOSE全溯源SE助手",
        category="流程与编排",
        description="INCOSE v5适配版全溯源系统工程助手，维护OR→DR→DS→MOD完整追溯链，基于Master RTM的JSON持久化实现全链路自动关联。",
        keywords=["se-traceability", "incose", "rtm", "requirements", "v-model", "iso-15288"],
    ),
    "se-workflow-master": SkillMeta(
        name="se-workflow-master",
        display_name="SE全流程专家 Workflow Master",
        category="流程与编排",
        description="遵循NASA V模型的软件系统工程全流程专家，自动诊断当前阶段并推进PRD→架构→设计→接口→测试→代码流水线。",
        keywords=["se-workflow", "v-model", "nasa", "system-engineering", "design-pipeline"],
        dependencies=[
            {"name": "incose-se-traceability", "version": ">=1.0.0", "optional": False},
        ],
        wave=2,
    ),
    "tech-architecture-review": SkillMeta(
        name="tech-architecture-review",
        display_name="技术架构评审专家",
        category="流程与编排",
        description="高级架构师视角的多维度结构化评审，覆盖技术方案、实现代码与架构文档，内置NASA SE手册检查清单。",
        keywords=["architecture-review", "code-audit", "nasa", "first-principles", "implementation-audit"],
    ),

    # ── 需求分析 ──
    "prd-generator": SkillMeta(
        name="prd-generator",
        display_name="PRD需求文档生成器",
        category="需求分析",
        description="通过结构化引导生成完整的产品需求文档(PRD)，内置AARRR/HEART/OKR度量框架，支持5种PRD模板适配不同场景。",
        keywords=["prd", "requirements", "product-management", "user-stories"],
    ),
    "doc-coauthoring": SkillMeta(
        name="doc-coauthoring",
        display_name="文档共创工作流",
        category="需求分析",
        description="人机协作文档共创三阶段工作流：上下文收集→逐段打磨→读者测试，确保AI输出经过人工确认和读者验证。",
        keywords=["documentation", "co-authoring", "collaboration", "reader-test"],
    ),

    # ── 架构与技术选型 ──
    "tech-stack-blueprint": SkillMeta(
        name="tech-stack-blueprint",
        display_name="技术选型蓝图 Tech Stack Blueprint",
        category="架构与技术选型",
        description="从PRD抽取约束条件，生成覆盖前后端/数据库/中间件/AI基础设施的完整技术选型蓝图。",
        keywords=["tech-selection", "architecture", "database", "middleware", "blueprint"],
    ),

    # ── 环境准备 ──
    "dev-environment-bootstrap": SkillMeta(
        name="dev-environment-bootstrap",
        display_name="开发环境搭建引导器",
        category="环境准备",
        description="通用开发环境搭建引导器：技术侦察→结构化确认→方案文档→逐阶段执行验收，覆盖Docker/DB/CI全链路。",
        keywords=["environment", "docker", "setup", "devcontainer", "bootstrap"],
    ),
    "notion-sync": SkillMeta(
        name="notion-sync",
        display_name="Notion同步工具",
        category="环境准备",
        description="Notion工作空间集成工具，通过Internal Integration API Token实现页面搜索、内容读取与Markdown同步。",
        keywords=["notion", "sync", "api", "markdown", "knowledge-base"],
    ),

    "se-doc-gen-and-review": SkillMeta(
        name="se-doc-gen-and-review",
        display_name="SE文档生成与评审闭环",
        category="架构与技术选型",
        description="系统工程文档生成与评审迭代工作流，自动执行需求拆解→生成→评审→修改→再评审循环直到Must-fix=0。",
        keywords=["design-doc", "review-loop", "se-workflow", "must-fix", "incose"],
        dependencies=[
            {"name": "incose-se-traceability", "version": ">=1.0.0", "optional": False},
            {"name": "se-workflow-master", "version": ">=1.0.0", "optional": False},
            {"name": "tech-architecture-review", "version": ">=1.0.0", "optional": False},
        ],
        wave=2,
    ),
    "api-design-principles": SkillMeta(
        name="api-design-principles",
        display_name="API设计原则",
        category="架构与技术选型",
        description="以开发者体验优先的REST/GraphQL API设计规范，覆盖资源建模、分页过滤、错误处理、HATEOAS等完整模式库。",
        keywords=["api-design", "rest", "graphql", "interface", "hateoas"],
    ),
    "fullstack-developer": SkillMeta(
        name="fullstack-developer",
        display_name="全栈开发架构",
        category="架构与技术选型",
        description="现代全栈Web开发架构参考，覆盖React/Node.js/PostgreSQL/TypeScript，提供标准目录结构与安全实践模板。",
        keywords=["fullstack", "react", "nodejs", "postgresql", "typescript"],
    ),
    "vercel-composition-patterns": SkillMeta(
        name="vercel-composition-patterns",
        display_name="React组合模式",
        category="架构与技术选型",
        description="解决前端组件布尔属性泛滥问题的React组合模式：复合组件、Context Provider、状态提升，适配React 19。",
        keywords=["react", "composition", "compound-component", "frontend-architecture"],
    ),

    # ── 代码开发 ──
    "vercel-react-best-practices": SkillMeta(
        name="vercel-react-best-practices",
        display_name="React性能最佳实践",
        category="代码开发",
        description="来自Vercel工程团队的57条React/Next.js性能优化规则，按CRITICAL到LOW 8级影响度排列。",
        keywords=["react", "nextjs", "performance", "vercel", "frontend", "optimization"],
    ),
    "building-native-ui": SkillMeta(
        name="building-native-ui",
        display_name="Expo原生UI开发指南",
        category="代码开发",
        description="基于Expo Router的移动端原生UI开发完整指南，遵循Apple HIG，覆盖路由/样式/交互/响应式设计。",
        keywords=["expo", "react-native", "mobile", "ios", "native-ui"],
    ),
    "ui-ux-pro-max": SkillMeta(
        name="ui-ux-pro-max",
        display_name="UI/UX设计智能系统",
        category="代码开发",
        description="可检索的设计知识数据库：50+风格、97配色方案、57字体搭配、99条UX准则，支持9种技术栈。",
        keywords=["ui-ux", "design-system", "color-palette", "typography", "tailwind", "shadcn"],
    ),
    "frontend-design": SkillMeta(
        name="frontend-design",
        display_name="高辨识度前端界面设计",
        category="代码开发",
        description="解决AI生成界面千篇一律问题，强制设计思考前置，产出有独特审美方向的专业级前端界面。",
        keywords=["frontend", "ui-design", "aesthetic", "anti-ai-look", "web-design"],
    ),
    "web-artifacts-builder": SkillMeta(
        name="web-artifacts-builder",
        display_name="Web成品构建器",
        category="代码开发",
        description="React+TypeScript+Vite+Tailwind+shadcn/ui完整工具链，支持初始化→开发→打包为单HTML文件。",
        keywords=["react", "vite", "shadcn", "single-html", "prototype", "artifact"],
    ),
    "mcp-builder": SkillMeta(
        name="mcp-builder",
        display_name="MCP服务开发指导",
        category="代码开发",
        description="创建高质量MCP服务的四阶段指南，使LLM通过标准化工具调用外部API，支持Python/TypeScript双栈。",
        keywords=["mcp", "model-context-protocol", "tool-server", "integration", "llm"],
    ),
    "claude-api": SkillMeta(
        name="claude-api",
        display_name="Claude API集成指南",
        category="代码开发",
        description="基于Claude API/Anthropic SDK/Agent SDK构建AI应用的开发指导，覆盖API调用、对话管理与工具使用。",
        keywords=["claude", "anthropic", "sdk", "agent", "ai-integration"],
    ),

    # ── 测试验证 ──
    "phodal-auto-dev-test-gen": SkillMeta(
        name="phodal-auto-dev-test-gen",
        display_name="单元测试自动生成",
        category="测试验证",
        description="基于phodal/auto-dev的单元测试生成器，遵循AAA模式，覆盖构造函数/方法行为/异常/边界/集成点。",
        keywords=["unit-test", "aaa-pattern", "test-generation", "jest", "vitest", "pytest"],
    ),
    "integration-test-runner": SkillMeta(
        name="integration-test-runner",
        display_name="Sprint联调测试执行器",
        category="测试验证",
        description="自动化Sprint联调验证：基础设施检查→后端启动→前端启动→E2E链路验证→契约测试→生成验证报告。",
        keywords=["integration-test", "e2e", "sprint-validation", "curl", "health-check"],
    ),
    "agent-browser": SkillMeta(
        name="agent-browser",
        display_name="浏览器自动化CLI",
        category="测试验证",
        description="基于Playwright的浏览器自动化工具，支持页面导航、表单填写、元素点击、截图、数据提取与E2E测试。",
        keywords=["browser-automation", "playwright", "e2e", "screenshot", "web-testing"],
    ),
    "web-design-guidelines": SkillMeta(
        name="web-design-guidelines",
        display_name="Web界面合规审查",
        category="测试验证",
        description="基于Vercel Labs实时规则集的UI合规性审查，逐条规则比对并输出精确定位结果（file:line格式）。",
        keywords=["web-guidelines", "ui-compliance", "accessibility", "vercel"],
    ),
    "ux-audit-runner": SkillMeta(
        name="ux-audit-runner",
        display_name="自动化UX审计引擎",
        category="测试验证",
        description="从文档提取用例→Playwright驱动浏览器逐步执行→截图取证→输出带量化评分和改进建议的UX审计报告。",
        keywords=["ux-audit", "quantitative", "screenshot", "playwright", "accessibility"],
    ),
    "webapp-testing": SkillMeta(
        name="webapp-testing",
        display_name="Web应用功能测试工具包",
        category="测试验证",
        description="基于Playwright的Web应用测试基础设施，采用侦察→行动模式，支持多服务生命周期管理和DOM快照。",
        keywords=["playwright", "functional-test", "web-app", "dom-snapshot"],
    ),
    "feature-ci-gate": SkillMeta(
        name="feature-ci-gate",
        display_name="Feature CI门禁",
        category="测试验证",
        description="Feature开发后的本地CI门禁一键执行，输出结构化失败报告含失败阶段、原因摘要和修复建议。",
        keywords=["ci-cd", "gate", "lint", "coverage", "github-actions"],
    ),

    # ── 质量门禁 ──
    "code-reviewer": SkillMeta(
        name="code-reviewer",
        display_name="代码审查执行器",
        category="质量门禁",
        description="标准化代码审查流水线，支持本地变更和远程PR，7维度分析（正确性/可维护性/安全性等）并输出结构化反馈。",
        keywords=["code-review", "pr-review", "7-pillars", "approve", "request-changes"],
    ),
    "code-review-excellence": SkillMeta(
        name="code-review-excellence",
        display_name="代码审查方法论",
        category="质量门禁",
        description="将代码审查从守门转变为知识共享的方法论，含4阶段审查流程、严重性标签体系和语言特定模式库。",
        keywords=["code-review", "methodology", "knowledge-sharing", "severity"],
    ),

    # ── 发布管理 ──
    "pr-creator": SkillMeta(
        name="pr-creator",
        display_name="PR创建器",
        category="发布管理",
        description="标准化PR创建8步流程：分支管理→变更提交→模板定位→预检运行→推送→创建，内置安全护栏。",
        keywords=["pull-request", "github", "conventional-commits", "pr-template"],
    ),
    "git-feature-commit": SkillMeta(
        name="git-feature-commit",
        display_name="Git特性提交与变更日志",
        category="发布管理",
        description="按Feature组织Git提交+同步更新CHANGELOG的标准化流程，遵循Conventional Commits和Keep a Changelog规范。",
        keywords=["git", "commit", "changelog", "conventional-commits"],
    ),
    "technical-launch-planner": SkillMeta(
        name="technical-launch-planner",
        display_name="技术产品发布规划器",
        category="发布管理",
        description="技术产品发布全流程框架：3级发布分层、开发者赋能检查清单、发布日Playbook和发布后复盘。",
        keywords=["launch", "release-planning", "gtm", "devrel", "sdk"],
    ),

    # ── 成果物格式化 ──
    "docx": SkillMeta(
        name="docx",
        display_name="Word文档处理引擎",
        category="成果物格式化",
        description="Word文档(.docx)全生命周期操作：创建/编辑/修订跟踪/目录/页眉页脚，底层XML级精确格式控制。",
        keywords=["word", "docx", "document", "format", "xml"],
    ),
    "xlsx": SkillMeta(
        name="xlsx",
        display_name="Excel表格处理引擎",
        category="成果物格式化",
        description="Excel表格(.xlsx/.csv/.tsv)处理引擎，强调用Excel公式而非Python计算，确保交付表格动态可更新。",
        keywords=["excel", "xlsx", "spreadsheet", "formula", "chart"],
    ),
    "pptx": SkillMeta(
        name="pptx",
        display_name="PPT演示文稿引擎",
        category="成果物格式化",
        description="PowerPoint演示文稿(.pptx)自动生成，在自动化与设计品质间取得平衡，含内容QA和视觉QA双重验证。",
        keywords=["powerpoint", "pptx", "presentation", "slides"],
    ),
    "pdf": SkillMeta(
        name="pdf",
        display_name="PDF处理引擎",
        category="成果物格式化",
        description="PDF全生命周期操作：读取提取(pdfplumber)→创建(reportlab)→合并拆分加密(pypdf)→OCR(pytesseract)。",
        keywords=["pdf", "merge", "split", "ocr", "form", "reportlab"],
    ),
    "internal-comms": SkillMeta(
        name="internal-comms",
        display_name="内部沟通写作引擎",
        category="成果物格式化",
        description="按公司惯用格式自动生成内部沟通文档：状态报告、3P更新、FAQ、事故报告、项目进展通报等。",
        keywords=["communication", "report", "3p-update", "faq", "newsletter"],
    ),

    # ── 设计与创意 ──
    "canvas-design": SkillMeta(
        name="canvas-design",
        display_name="视觉设计工具",
        category="设计与创意",
        description="以设计哲学为先的视觉艺术创作（.png/.pdf），强调艺术品级别的工匠精神和形式/空间/色彩表达。",
        keywords=["visual-design", "poster", "png", "pdf-art", "canvas"],
    ),
    "algorithmic-art": SkillMeta(
        name="algorithmic-art",
        display_name="算法艺术生成器",
        category="设计与创意",
        description="基于p5.js的参数化生成艺术：流场/粒子系统/噪声场，支持种子随机复现和交互参数调节。",
        keywords=["generative-art", "p5js", "flow-field", "particles", "creative-coding"],
    ),
    "brand-guidelines": SkillMeta(
        name="brand-guidelines",
        display_name="品牌风格规范",
        category="设计与创意",
        description="将品牌配色(#141413/#faf9f5/#d97757)和字体(Poppins/Lora)统一应用到任何输出成果物。",
        keywords=["brand", "anthropic", "color", "typography", "style-guide"],
    ),
    "theme-factory": SkillMeta(
        name="theme-factory",
        display_name="主题工厂",
        category="设计与创意",
        description="10套预设专业主题（Ocean Depths/Forest Canopy等），一键应用到PPT/文档/页面，也可自定义生成新主题。",
        keywords=["theme", "preset", "styling", "color-scheme"],
    ),
    "slack-gif-creator": SkillMeta(
        name="slack-gif-creator",
        display_name="Slack GIF制作器",
        category="设计与创意",
        description="在Slack尺寸约束(128×128 emoji/480×480消息)内创建优化的动画GIF，含验证工具。",
        keywords=["gif", "slack", "animation", "emoji"],
    ),

    # ── Skill基建 ──
    "skill-creator": SkillMeta(
        name="skill-creator",
        display_name="Skill创建指导器",
        category="Skill基建",
        description="Skill创建方法论：三层渐进披露设计(元数据→正文→资源)、六步创建流程，含eval基准测试和优化。",
        keywords=["skill-builder", "eval", "optimization", "template", "meta"],
    ),
    "template": SkillMeta(
        name="template",
        display_name="Skill模板骨架",
        category="Skill基建",
        description="新Skill的最小可编辑初始骨架，统一元数据和正文占位符，降低新能力补建成本。",
        keywords=["scaffold", "boilerplate", "skeleton", "template"],
    ),
}


def resolve_skill_md(skill_name: str, project_root: Path) -> Path | None:
    project_path = project_root / PROJECT_SKILLS_DIR / skill_name / "SKILL.md"
    if project_path.exists():
        return project_path
    user_path = USER_SKILLS_DIR / skill_name / "SKILL.md"
    if user_path.exists():
        return user_path
    return None


def generate_skill_json(meta: SkillMeta) -> dict:
    data: dict = {
        "name": meta.name,
        "version": "1.4.0",
        "display_name": meta.display_name,
        "category": meta.category,
        "description": meta.description,
        "author": AUTHOR,
        "license": "MIT",
        "keywords": meta.keywords,
        "platforms": meta.platforms,
        "entry_point": "SKILL.md",
    }
    if meta.dependencies:
        data["dependencies"] = meta.dependencies
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SkillHub publish packages")
    parser.add_argument(
        "--output-dir",
        default="skillhub-packages",
        help="Output directory for generated packages (default: skillhub-packages)",
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root directory (default: current directory)",
    )
    args = parser.parse_args()

    project_root = Path(args.project_root).resolve()
    output_dir = project_root / args.output_dir

    if output_dir.exists():
        shutil.rmtree(output_dir)

    stats = {"wave1": 0, "wave2": 0, "wave3": 0, "skipped": 0}

    for skill_name, meta in sorted(SKILL_REGISTRY.items()):
        skill_md = resolve_skill_md(skill_name, project_root)
        if skill_md is None:
            print(f"  ⚠️  SKIP {skill_name}: SKILL.md not found")
            stats["skipped"] += 1
            continue

        wave_dir = output_dir / f"wave{meta.wave}" / skill_name
        wave_dir.mkdir(parents=True, exist_ok=True)

        skill_json = generate_skill_json(meta)
        (wave_dir / "skill.json").write_text(json.dumps(skill_json, indent=2, ensure_ascii=False) + "\n")

        shutil.copy2(skill_md, wave_dir / "SKILL.md")

        stats[f"wave{meta.wave}"] += 1
        print(f"  ✅ {skill_name} → wave{meta.wave}/{skill_name}/ [{meta.category}]")

    # Generate batch-publish.sh
    batch_script = output_dir / "batch-publish.sh"
    batch_script.write_text(
        '#!/bin/bash\n'
        '# Batch publish all Skills to SkillHub in dependency order.\n'
        '# Usage: cd skillhub-packages && bash batch-publish.sh [--dry-run]\n'
        '\n'
        'set -e\n'
        'DRY_RUN="${1:-}"\n'
        '\n'
        'for wave in wave1 wave2 wave3; do\n'
        '  echo ""\n'
        '  echo "═══════════════════════════════════════"\n'
        '  echo "  Publishing $wave"\n'
        '  echo "═══════════════════════════════════════"\n'
        '  if [ ! -d "$wave" ]; then\n'
        '    echo "  (no packages in $wave, skipping)"\n'
        '    continue\n'
        '  fi\n'
        '  for skill_dir in "$wave"/*/; do\n'
        '    skill_name=$(basename "$skill_dir")\n'
        '    echo ""\n'
        '    echo "→ Publishing $skill_name ($wave)..."\n'
        '    (cd "$skill_dir" && SKILLHUB_SKIP_AUTH=1 uv run --project "$PWD/../../../cli" skillhub publish --yes $DRY_RUN)\n'
        '    echo "  ✅ $skill_name done"\n'
        '  done\n'
        'done\n'
        '\n'
        'echo ""\n'
        'echo "🎉 All waves published successfully!"\n'
    )
    os.chmod(batch_script, 0o755)

    # Generate category summary
    categories: dict[str, list[str]] = {}
    for name, meta in SKILL_REGISTRY.items():
        categories.setdefault(meta.category, []).append(name)

    summary_md = output_dir / "CATEGORY_SUMMARY.md"
    lines = ["# SkillHub Category Summary\n\n"]
    lines.append(f"Total: {len(SKILL_REGISTRY)} Skills across {len(categories)} categories\n\n")
    for cat in sorted(categories):
        skills = sorted(categories[cat])
        lines.append(f"## `{cat}` ({len(skills)})\n\n")
        for s in skills:
            meta = SKILL_REGISTRY[s]
            lines.append(f"- **{s}** — {meta.display_name}: {meta.description[:80]}...\n")
        lines.append("\n")
    summary_md.write_text("".join(lines))

    print("\n" + "=" * 50)
    print(f"📦 Packages generated in: {output_dir}")
    print(f"   Wave 1 (no deps):     {stats['wave1']} skills")
    print(f"   Wave 2 (1-level):     {stats['wave2']} skills")
    print(f"   Wave 3 (multi-level): {stats['wave3']} skills")
    if stats["skipped"]:
        print(f"   ⚠️  Skipped:           {stats['skipped']} skills (SKILL.md not found)")
    print(f"\n🚀 To publish: cd {args.output_dir} && bash batch-publish.sh [--dry-run]")


if __name__ == "__main__":
    main()
