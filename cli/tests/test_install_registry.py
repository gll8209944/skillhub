"""TC-12-13 ~ TC-12-15: InstallRegistry unit tests."""

from __future__ import annotations

from pathlib import Path

from skillhub_cli.domain.install import InstalledRecord
from skillhub_cli.infrastructure.install_registry import InstallRegistry


def _make_record(name: str = "my-skill") -> InstalledRecord:
    return InstalledRecord(
        name=name,
        version="1.0.0",
        agent_type="cursor",
        installed_at="2026-03-22T10:00:00Z",
        dependencies=["dep-a"],
    )


def test_add_and_load(tmp_path: Path) -> None:
    reg = InstallRegistry()
    record = _make_record()
    reg.add(tmp_path, record)

    loaded = reg.load(tmp_path)
    assert "my-skill" in loaded
    assert loaded["my-skill"].version == "1.0.0"
    assert loaded["my-skill"].dependencies == ["dep-a"]


def test_remove(tmp_path: Path) -> None:
    reg = InstallRegistry()
    reg.add(tmp_path, _make_record())
    assert reg.is_installed(tmp_path, "my-skill")

    reg.remove(tmp_path, "my-skill")
    assert not reg.is_installed(tmp_path, "my-skill")


def test_load_empty(tmp_path: Path) -> None:
    reg = InstallRegistry()
    assert reg.load(tmp_path) == {}
