"""TC-12-01 ~ TC-12-06: AgentLayoutAdapter unit tests."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

import pytest

from skillhub_cli.infrastructure.agent_layout import AgentLayoutAdapter


@pytest.fixture()
def adapter() -> AgentLayoutAdapter:
    return AgentLayoutAdapter()


def test_detect_cursor(tmp_path: Path) -> None:
    (tmp_path / ".cursor").mkdir()
    assert AgentLayoutAdapter.detect(tmp_path) == "cursor"


def test_detect_claude(tmp_path: Path) -> None:
    (tmp_path / ".claude").mkdir()
    assert AgentLayoutAdapter.detect(tmp_path) == "claude-code"


def test_detect_default(tmp_path: Path) -> None:
    assert AgentLayoutAdapter.detect(tmp_path) == "cursor"


def test_install_path_cursor(tmp_path: Path) -> None:
    result = AgentLayoutAdapter.install_path(tmp_path, "my-skill", "cursor")
    assert result == tmp_path / ".cursor" / "skills" / "my-skill"


def test_install_path_claude(tmp_path: Path) -> None:
    result = AgentLayoutAdapter.install_path(tmp_path, "my-skill", "claude-code")
    assert result == tmp_path / ".claude" / "plugins" / "my-skill"


def _make_tarball(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, content in files.items():
            data = content.encode()
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def test_extract(tmp_path: Path) -> None:
    tarball = _make_tarball({"SKILL.md": "# Hello", "src/main.py": "pass"})
    target = tmp_path / "my-skill"
    count = AgentLayoutAdapter.extract(tarball, target)
    assert count == 2
    assert (target / "SKILL.md").read_text() == "# Hello"
