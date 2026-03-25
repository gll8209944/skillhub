"""Use case: scaffold a new Skill project."""

from __future__ import annotations

import json
from pathlib import Path

from skillhub_cli.domain.manifest import SkillManifest

TEMPLATES: dict[str, dict] = {
    "basic": {
        "agent_types": ["cursor"],
        "dependencies": {},
        "keywords": [],
    },
    "with-deps": {
        "agent_types": ["cursor"],
        "dependencies": {"example-dep": "^1.0.0"},
        "keywords": [],
    },
    "orchestrator": {
        "agent_types": ["cursor", "claude-code"],
        "dependencies": {},
        "keywords": ["orchestrator"],
    },
}


class InitUseCase:
    def execute(self, name: str, template: str, target_dir: Path) -> Path:
        tpl = TEMPLATES.get(template, TEMPLATES["basic"])
        manifest = SkillManifest(
            name=name,
            version="0.1.0",
            description="",
            author="",
            **tpl,
        )
        target_dir.mkdir(parents=True, exist_ok=False)
        self._write_skill_json(target_dir, manifest)
        self._write_skill_md(target_dir, name)
        self._write_readme(target_dir, name)
        return target_dir

    @staticmethod
    def _write_skill_json(target: Path, m: SkillManifest) -> None:
        data = {
            "name": m.name,
            "version": m.version,
            "description": m.description,
            "author": m.author,
            "agent_types": m.agent_types,
        }
        if m.dependencies:
            data["dependencies"] = m.dependencies
        if m.keywords:
            data["keywords"] = m.keywords
        (target / "skill.json").write_text(json.dumps(data, indent=2) + "\n")

    @staticmethod
    def _write_skill_md(target: Path, name: str) -> None:
        content = (
            f"# {name}\n\n"
            "Replace with description of the skill and when Claude should use it.\n"
        )
        (target / "SKILL.md").write_text(content)

    @staticmethod
    def _write_readme(target: Path, name: str) -> None:
        content = (
            f"# {name}\n\n"
            "## Overview\n\n"
            "Describe your skill here.\n\n"
            "## Installation\n\n"
            "```bash\n"
            f"skillhub install {name}\n"
            "```\n"
        )
        (target / "README.md").write_text(content)
