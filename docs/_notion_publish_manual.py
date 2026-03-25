#!/usr/bin/env python3
"""One-off: push SkillHub user manual Markdown to Notion (requires NOTION_TOKEN env)."""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://api.notion.com/v1"
MD_PATH = os.path.join(os.path.dirname(__file__), "SkillHub_用户使用手册_v1.0.md")
# 软件开发AI化 — AI 开发主题子主页
PARENT_PAGE = "320a4400-33e1-8048-af77-f0e8f7a4f546"
NEW_TITLE = "SkillHub 用户使用手册 v1.3"


def notion_request(method: str, path: str, payload: dict | None = None) -> dict:
    token = os.environ.get("NOTION_TOKEN", "").strip()
    if not token:
        sys.exit("Set NOTION_TOKEN")
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        API + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        raise SystemExit(f"HTTP {e.code}: {body}") from e


def chunk_text(s: str, n: int = 1900) -> list[str]:
    return [s[i : i + n] for i in range(0, len(s), n)]


def md_to_blocks(text: str) -> list[dict]:
    lines = text.splitlines()
    blocks: list[dict] = []
    i = 0
    in_code = False
    code_lines: list[str] = []
    code_lang = "plain text"

    def flush_code() -> None:
        nonlocal code_lines, code_lang
        if not code_lines:
            return
        content = "\n".join(code_lines)
        for part in chunk_text(content, 1900):
            blocks.append(
                {
                    "object": "block",
                    "type": "code",
                    "code": {
                        "rich_text": [{"type": "text", "text": {"content": part}}],
                        "caption": [],
                        "language": code_lang if code_lang in CODE_LANGS else "plain text",
                    },
                }
            )
        code_lines = []
        code_lang = "plain text"

    while i < len(lines):
        line = lines[i]
        raw = line.rstrip("\n")

        if raw.strip().startswith("```"):
            if not in_code:
                in_code = True
                code_lang = raw.strip()[3:].strip() or "plain text"
                code_lines = []
            else:
                in_code = False
                flush_code()
            i += 1
            continue

        if in_code:
            code_lines.append(raw)
            i += 1
            continue

        if raw.strip() == "---":
            blocks.append({"object": "block", "type": "divider", "divider": {}})
            i += 1
            continue

        if raw.startswith("# ") and not raw.startswith("## "):
            blocks.append(
                {
                    "object": "block",
                    "type": "heading_1",
                    "heading_1": {
                        "rich_text": [{"type": "text", "text": {"content": raw[2:].strip()[:1990]}}]
                    },
                }
            )
            i += 1
            continue
        if raw.startswith("## ") and not raw.startswith("### "):
            blocks.append(
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"type": "text", "text": {"content": raw[3:].strip()[:1990]}}]
                    },
                }
            )
            i += 1
            continue
        if raw.startswith("### "):
            blocks.append(
                {
                    "object": "block",
                    "type": "heading_3",
                    "heading_3": {
                        "rich_text": [{"type": "text", "text": {"content": raw[4:].strip()[:1990]}}]
                    },
                }
            )
            i += 1
            continue

        if raw.strip().startswith("|"):
            tbl: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl.append(lines[i].rstrip())
                i += 1
            content = "\n".join(tbl)
            for part in chunk_text(content, 1900):
                blocks.append(
                    {
                        "object": "block",
                        "type": "code",
                        "code": {
                            "rich_text": [{"type": "text", "text": {"content": part}}],
                            "caption": [],
                            "language": "markdown",
                        },
                    }
                )
            continue

        st = raw.strip()
        if st.startswith(("- ", "* ")) and not st.startswith("**"):
            blocks.append(
                {
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": st[2:][:1990]}}]
                    },
                }
            )
            i += 1
            continue

        if re.match(r"^\d+\.\s+", st):
            txt = re.sub(r"^\d+\.\s+", "", st)
            blocks.append(
                {
                    "object": "block",
                    "type": "numbered_list_item",
                    "numbered_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": txt[:1990]}}]
                    },
                }
            )
            i += 1
            continue

        if st.startswith("> "):
            blocks.append(
                {
                    "object": "block",
                    "type": "quote",
                    "quote": {
                        "rich_text": [{"type": "text", "text": {"content": st[2:][:1990]}}]
                    },
                }
            )
            i += 1
            continue

        if st == "":
            i += 1
            continue

        for part in chunk_text(raw.strip(), 1990):
            blocks.append(
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": [{"type": "text", "text": {"content": part}}]},
                }
            )
        i += 1

    if in_code:
        flush_code()
    return blocks


CODE_LANGS = frozenset(
    {
        "abap",
        "arduino",
        "bash",
        "basic",
        "c",
        "clojure",
        "coffeescript",
        "c++",
        "c#",
        "css",
        "dart",
        "diff",
        "docker",
        "elixir",
        "elm",
        "erlang",
        "flow",
        "fortran",
        "f#",
        "gherkin",
        "glsl",
        "go",
        "graphql",
        "groovy",
        "haskell",
        "html",
        "java",
        "javascript",
        "json",
        "julia",
        "kotlin",
        "latex",
        "less",
        "lisp",
        "livescript",
        "lua",
        "makefile",
        "markdown",
        "markup",
        "matlab",
        "mermaid",
        "nix",
        "objective-c",
        "ocaml",
        "pascal",
        "perl",
        "php",
        "plain text",
        "powershell",
        "prolog",
        "protobuf",
        "python",
        "r",
        "reason",
        "ruby",
        "rust",
        "sass",
        "scala",
        "scheme",
        "scss",
        "shell",
        "sql",
        "swift",
        "typescript",
        "vb.net",
        "verilog",
        "vhdl",
        "visual basic",
        "webassembly",
        "xml",
        "yaml",
        "java/c/c++/c#",
    }
)


def append_blocks(page_id: str, batch: list[dict]) -> None:
    notion_request("PATCH", f"/blocks/{page_id}/children", {"children": batch})
    time.sleep(0.35)


def main() -> None:
    md = open(MD_PATH, encoding="utf-8").read()
    # 去掉文件最外层标题（Notion 页面标题已占用）
    if md.lstrip().startswith("# "):
        md = re.sub(r"^#\s+.+\n+", "", md.lstrip(), count=1)

    blocks = md_to_blocks(md)
    print(f"Parsed {len(blocks)} blocks from markdown", file=sys.stderr)

    created = notion_request(
        "POST",
        "/pages",
        {
            "parent": {"page_id": PARENT_PAGE},
            "properties": {
                "title": {
                    "title": [{"type": "text", "text": {"content": NEW_TITLE}}],
                }
            },
        },
    )
    new_id = created["id"]
    print(f"Created page {new_id}", file=sys.stderr)

    for i in range(0, len(blocks), 90):
        append_blocks(new_id, blocks[i : i + 90])
        print(f"  appended {min(i + 90, len(blocks))}/{len(blocks)}", file=sys.stderr)

    # 在「软件开发AI化」主页顶部插入导航：先取现有子块，再 prepend 需要拆两步
    # Notion 不支持 insert at 0；在父页末尾追加「链接区」
    link_blocks = [
        {
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [
                    {"type": "text", "text": {"content": "📘 SkillHub："}},
                    {
                        "type": "mention",
                        "mention": {"type": "page", "page": {"id": new_id}}},
                    {
                        "type": "text",
                        "text": {
                            "content": " — CLI / Marketplace 使用说明（仓库 docs 同步 v1.3）",
                        },
                    },
                ],
                "icon": {"emoji": "📗"},
                "color": "gray_background",
            },
        }
    ]
    append_blocks(PARENT_PAGE, link_blocks)
    print(f"Appended link callout on parent {PARENT_PAGE}", file=sys.stderr)

    url = created.get("url", "")
    print(json.dumps({"page_id": new_id, "url": url}, ensure_ascii=False))


if __name__ == "__main__":
    main()
