"""Unit tests for deps command logic."""

from skillhub_cli.commands.deps_cmd import _build_tree, _flat_deps, _reverse_deps
from skillhub_cli.domain.install import InstalledRecord


def _make_record(name: str, deps: list[str]) -> InstalledRecord:
    return InstalledRecord(
        name=name, version="1.0.0", agent_type="cursor",
        installed_at="2026-01-01", dependencies=deps,
    )


class TestDepsLogic:
    def test_build_tree(self):
        records = {
            "a": _make_record("a", ["b", "c"]),
            "b": _make_record("b", ["c"]),
            "c": _make_record("c", []),
        }
        lines = _build_tree(records, "a")
        assert lines[0] == "a"
        assert "  b" in lines[1]
        assert "    c" in lines[2]
        assert "  c" in lines[3]

    def test_flat_deps(self):
        records = {
            "a": _make_record("a", ["b", "c"]),
            "b": _make_record("b", ["c"]),
            "c": _make_record("c", []),
        }
        result = _flat_deps(records, "a")
        assert result == ["b", "c"]

    def test_flat_deps_empty(self):
        records = {"a": _make_record("a", [])}
        result = _flat_deps(records, "a")
        assert result == []

    def test_reverse_deps(self):
        records = {
            "a": _make_record("a", ["c"]),
            "b": _make_record("b", ["c"]),
            "c": _make_record("c", []),
        }
        result = _reverse_deps(records, "c")
        assert result == ["a", "b"]

    def test_reverse_deps_none(self):
        records = {"a": _make_record("a", [])}
        result = _reverse_deps(records, "a")
        assert result == []
