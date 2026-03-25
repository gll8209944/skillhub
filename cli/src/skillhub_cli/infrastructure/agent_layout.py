"""Agent layout adapter — Cursor / Claude Code directory conventions."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path


class AgentLayoutAdapter:
    """Maps agent type to installation paths and extraction logic."""

    SUPPORTED_AGENTS = ("cursor", "claude-code")

    @staticmethod
    def detect(project_dir: Path) -> str:
        if (project_dir / ".cursor").is_dir():
            return "cursor"
        if (project_dir / ".claude").is_dir():
            return "claude-code"
        return "cursor"

    @staticmethod
    def install_path(project_dir: Path, name: str, agent: str) -> Path:
        if agent == "claude-code":
            return project_dir / ".claude" / "plugins" / name
        return project_dir / ".cursor" / "skills" / name

    @staticmethod
    def extract(tarball_bytes: bytes, target_dir: Path) -> int:
        """Extract tar.gz to *target_dir*, return file count."""
        target_dir.mkdir(parents=True, exist_ok=True)
        count = 0
        with tarfile.open(fileobj=io.BytesIO(tarball_bytes), mode="r:gz") as tf:
            for member in tf.getmembers():
                if member.isfile():
                    tf.extract(member, path=target_dir, filter="data")
                    count += 1
        return count
