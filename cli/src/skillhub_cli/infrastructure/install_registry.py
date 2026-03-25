"""Manage .installed.json — local ledger of installed skills."""

from __future__ import annotations

import json
from pathlib import Path

from skillhub_cli.domain.install import InstalledRecord

REGISTRY_FILE = ".installed.json"


class InstallRegistry:
    def load(self, project_dir: Path) -> dict[str, InstalledRecord]:
        path = project_dir / REGISTRY_FILE
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return {k: InstalledRecord.from_dict(v) for k, v in data.items()}

    def save(self, project_dir: Path, records: dict[str, InstalledRecord]) -> None:
        path = project_dir / REGISTRY_FILE
        data = {k: v.to_dict() for k, v in records.items()}
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def add(self, project_dir: Path, record: InstalledRecord) -> None:
        records = self.load(project_dir)
        records[record.name] = record
        self.save(project_dir, records)

    def remove(self, project_dir: Path, name: str) -> None:
        records = self.load(project_dir)
        records.pop(name, None)
        self.save(project_dir, records)

    def is_installed(self, project_dir: Path, name: str) -> bool:
        return name in self.load(project_dir)
