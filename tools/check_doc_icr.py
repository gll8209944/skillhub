#!/usr/bin/env python3
"""Gate 7 辅助：校验 DOC-ICR（实现一致性检查报告）是否包含任务包章节与必选小节标题。

用法（在 SkillHub 仓库根目录执行）:
  python tools/check_doc_icr.py --report docs/W5/W5_实现与文档一致性检查报告_v1.0.md --task SH-19
  python tools/check_doc_icr.py --report docs/W5/SH-19/SH-19_实现一致性检查报告_v1.0.md --standalone

退出码: 0=通过, 1=未通过
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LABELS = ("需求来源", "实现范围", "测试证据", "偏差说明", "结论")


def extract_task_section(text: str, task_id: str) -> str | None:
    """从 Sprint 级 ICR 中提取 `## SH-xx` 章节（到下一 `## ` 为止）。"""
    pat = rf"^##\s+{re.escape(task_id)}\b[^\n]*\n"
    m = re.search(pat, text, flags=re.MULTILINE)
    if not m:
        return None
    start = m.end()
    rest = text[start:]
    nxt = re.search(r"^##\s+", rest, flags=re.MULTILINE)
    end = nxt.start() if nxt else len(rest)
    return rest[:end]


def heading_pattern(label: str) -> re.Pattern[str]:
    # ## 1. 需求来源 / ### 需求来源 / ## 需求来源
    return re.compile(rf"^#{{2,3}}\s*(?:\d+\.\s*)?{re.escape(label)}\s*$", re.MULTILINE)


def validate_section(section: str, context: str) -> list[str]:
    errs: list[str] = []
    for label in LABELS:
        if not heading_pattern(label).search(section):
            errs.append(f"{context}: 缺少标题「{label}」（需 ## 或 ### 行）")
    return errs


def main() -> int:
    p = argparse.ArgumentParser(description="校验 DOC-ICR 章节结构")
    p.add_argument("--report", required=True, type=Path, help="ICR Markdown 文件路径")
    p.add_argument("--task", help="任务包 ID，如 SH-19（Sprint 级汇总报告时必填）")
    p.add_argument(
        "--standalone",
        action="store_true",
        help="单任务 ICR：不解析 ## SH-xx，对全文校验五节（## 1. xxx 或 ### xxx）",
    )
    args = p.parse_args()

    if not args.report.is_file():
        print(f"ERROR: 报告文件不存在: {args.report}", file=sys.stderr)
        return 1

    text = args.report.read_text(encoding="utf-8")
    errors: list[str] = []

    if args.standalone:
        errors.extend(validate_section(text, context="standalone"))
    else:
        if not args.task:
            print("ERROR: Sprint 级报告须指定 --task SH-xx，或使用 --standalone", file=sys.stderr)
            return 1
        section = extract_task_section(text, args.task)
        if section is None:
            errors.append(f"未找到任务章节: ## {args.task}")
        else:
            errors.extend(validate_section(section, context=f"task {args.task}"))

    if errors:
        for e in errors:
            print(f"DOC-ICR check FAIL: {e}", file=sys.stderr)
        return 1
    print("DOC-ICR check OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
