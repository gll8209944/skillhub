"""tar.gz packaging with exclusion rules and SHA256 digest."""

from __future__ import annotations

import hashlib
import io
import tarfile
from pathlib import Path

from skillhub_cli.domain.manifest import PackageBundle

_EXCLUDE_DIRS = {".git", "__pycache__", "node_modules", ".venv", ".mypy_cache", ".pytest_cache"}
_EXCLUDE_SUFFIXES = {".pyc", ".pyo"}
_EXCLUDE_NAMES = {".DS_Store", "Thumbs.db"}


class Packager:
    def build(self, project_dir: Path) -> PackageBundle:
        buf = io.BytesIO()
        count = 0
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for path in sorted(project_dir.rglob("*")):
                if path.is_dir():
                    continue
                if self._should_exclude(path, project_dir):
                    continue
                arcname = str(path.relative_to(project_dir))
                tar.add(str(path), arcname=arcname)
                count += 1
        data = buf.getvalue()
        sha = hashlib.sha256(data).hexdigest()
        return PackageBundle(data=data, sha256=sha, size=len(data), file_count=count)

    @staticmethod
    def _should_exclude(path: Path, root: Path) -> bool:
        rel = path.relative_to(root)
        parts = rel.parts
        for part in parts:
            if part in _EXCLUDE_DIRS:
                return True
        if path.suffix in _EXCLUDE_SUFFIXES:
            return True
        if path.name in _EXCLUDE_NAMES:
            return True
        return False
