"""Unit tests for lifecycle command logic (update/uninstall/outdated/check)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from skillhub_cli.commands.check_cmd import Issue, run_checks
from skillhub_cli.commands.outdated_cmd import find_outdated
from skillhub_cli.commands.uninstall_cmd import find_orphans, find_reverse_deps
from skillhub_cli.commands.update_cmd import compute_update_plan
from skillhub_cli.core.errors import PackageNotFoundError
from skillhub_cli.domain.install import InstalledRecord


def _rec(name: str, version: str = "1.0.0", deps: list[str] | None = None) -> InstalledRecord:
    return InstalledRecord(
        name=name,
        version=version,
        agent_type="cursor",
        installed_at="2026-01-01T00:00:00Z",
        dependencies=deps or [],
    )


# --- update logic ---

class TestComputeUpdatePlan:
    def test_has_update(self):
        records = {"foo": _rec("foo", "1.0.0")}
        info_client = MagicMock()
        info_client.get_skill.return_value = {"latest_version": "2.0.0"}
        plan = compute_update_plan(records, info_client, "foo")
        assert plan == [("foo", "1.0.0", "2.0.0")]

    def test_already_latest(self):
        records = {"foo": _rec("foo", "1.0.0")}
        info_client = MagicMock()
        info_client.get_skill.return_value = {"latest_version": "1.0.0"}
        plan = compute_update_plan(records, info_client, "foo")
        assert plan == []

    def test_not_installed_raises(self):
        info_client = MagicMock()
        with pytest.raises(PackageNotFoundError):
            compute_update_plan({}, info_client, "nonexist")


# --- uninstall logic ---

class TestFindReverseDeps:
    def test_has_reverse(self):
        records = {
            "a": _rec("a", deps=["b"]),
            "b": _rec("b"),
        }
        assert find_reverse_deps(records, "b") == ["a"]

    def test_no_reverse(self):
        records = {
            "a": _rec("a"),
            "b": _rec("b"),
        }
        assert find_reverse_deps(records, "b") == []


class TestFindOrphans:
    def test_orphan_found(self):
        records = {
            "app": _rec("app", deps=["lib"]),
            "lib": _rec("lib"),
        }
        assert find_orphans(records, "app") == ["lib"]

    def test_no_orphan_shared(self):
        records = {
            "app1": _rec("app1", deps=["lib"]),
            "app2": _rec("app2", deps=["lib"]),
            "lib": _rec("lib"),
        }
        assert find_orphans(records, "app1") == []


# --- outdated logic ---

class TestFindOutdated:
    def test_has_outdated(self):
        records = {"foo": _rec("foo", "1.0.0")}
        info_client = MagicMock()
        info_client.get_skill.return_value = {"latest_version": "2.0.0"}
        result = find_outdated(records, info_client)
        assert result == [("foo", "1.0.0", "2.0.0")]

    def test_all_current(self):
        records = {"foo": _rec("foo", "1.0.0")}
        info_client = MagicMock()
        info_client.get_skill.return_value = {"latest_version": "1.0.0"}
        result = find_outdated(records, info_client)
        assert result == []


# --- check logic ---

class TestRunChecks:
    def test_missing_dir(self, tmp_path: Path):
        records = {"foo": _rec("foo")}
        issues = run_checks(records, tmp_path)
        dir_issues = [i for i in issues if "directory missing" in i.problem]
        assert len(dir_issues) == 1

    def test_missing_dep(self, tmp_path: Path):
        records = {"app": _rec("app", deps=["missing"])}
        (tmp_path / ".cursor" / "skills" / "app").mkdir(parents=True)
        issues = run_checks(records, tmp_path)
        dep_issues = [i for i in issues if "Missing dependency" in i.problem]
        assert len(dep_issues) == 1

    def test_all_ok(self, tmp_path: Path):
        records = {"app": _rec("app")}
        (tmp_path / ".cursor" / "skills" / "app").mkdir(parents=True)
        issues = run_checks(records, tmp_path)
        assert issues == []
