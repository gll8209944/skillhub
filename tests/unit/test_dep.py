"""Tests for the skillhub.dep sub-package (SH-08)."""

import pytest

from skillhub.dep.application.registry_port import DependencyDeclaration, RegistryReader
from skillhub.dep.application.resolver import DependencyResolver, ResolvedDependency
from skillhub.dep.domain.constraints import VersionConstraint
from skillhub.dep.domain.dag import DependencyGraph
from skillhub.dep.domain.errors import ConflictError, CyclicDependencyError, MissingDependencyError
from skillhub.dep.domain.semver_utils import parse_version, satisfies


class FakeRegistry:
    """In-memory :class:`RegistryReader` for unit tests."""

    def __init__(self) -> None:
        self.versions: dict[str, list[str]] = {}
        self.deps: dict[tuple[str, str], list[DependencyDeclaration]] = {}

    def list_versions(self, name: str) -> list[str]:
        return list(self.versions.get(name, []))

    def get_dependencies(self, name: str, version: str) -> list[DependencyDeclaration]:
        return list(self.deps.get((name, version), []))

    def list_reverse_dependents(self, name: str) -> list[str]:
        importers: set[str] = set()
        for (skill, _ver), decls in self.deps.items():
            for d in decls:
                if not d.optional and d.name == name:
                    importers.add(skill)
        return sorted(importers)


def _r() -> FakeRegistry:
    return FakeRegistry()


class TestSemverUtils:
    def test_parse_valid_version(self) -> None:
        v = parse_version("1.2.3")
        assert v.major == 1
        assert v.minor == 2
        assert v.patch == 3

    def test_parse_invalid_version(self) -> None:
        with pytest.raises(ValueError):
            parse_version("not.a.version")

    def test_satisfies_gte(self) -> None:
        assert satisfies("1.5.0", ">=1.0.0")
        assert not satisfies("0.9.0", ">=1.0.0")

    def test_satisfies_lt(self) -> None:
        assert satisfies("1.9.9", "<2.0.0")
        assert not satisfies("2.0.0", "<2.0.0")

    def test_satisfies_combined(self) -> None:
        assert satisfies("1.5.0", ">=1.0.0,<2.0.0")
        assert not satisfies("2.0.0", ">=1.0.0,<2.0.0")

    def test_satisfies_caret(self) -> None:
        assert satisfies("1.2.5", "^1.2.0")
        assert satisfies("1.9.0", "^1.2.0")
        assert not satisfies("2.0.0", "^1.2.0")

    def test_satisfies_tilde(self) -> None:
        assert satisfies("1.2.5", "~1.2.0")
        assert not satisfies("1.3.0", "~1.2.0")

    def test_satisfies_star_wildcard(self) -> None:
        assert satisfies("3.4.5", "*")

    def test_satisfies_major_star(self) -> None:
        assert satisfies("1.9.0", "1.*")
        assert not satisfies("2.0.0", "1.*")

    def test_satisfies_equals_star(self) -> None:
        assert satisfies("0.1.0", "=*")


class TestVersionConstraint:
    def test_matches_delegates_to_satisfies(self) -> None:
        c = VersionConstraint(">=1.0.0,<2.0.0")
        assert c.matches("1.5.0")
        assert not c.matches("2.0.0")

    def test_str_returns_raw(self) -> None:
        assert str(VersionConstraint("^1.0.0")) == "^1.0.0"


class TestDependencyGraph:
    def test_simple_chain(self) -> None:
        g = DependencyGraph()
        g.add_dependency("a", "b")
        g.add_dependency("b", "c")
        order = g.resolve_order()
        assert order.index("c") < order.index("b") < order.index("a")

    def test_cycle_raises_with_path(self) -> None:
        g = DependencyGraph()
        g.add_dependency("a", "b")
        g.add_dependency("b", "a")
        with pytest.raises(CyclicDependencyError) as ei:
            g.resolve_order()
        assert len(ei.value.path) >= 2
        assert ei.value.path[0] == ei.value.path[-1]

    def test_find_cycle_path_triangle(self) -> None:
        g = DependencyGraph()
        g.add_dependency("a", "b")
        g.add_dependency("b", "c")
        g.add_dependency("c", "a")
        cyc = g.find_cycle_path()
        assert cyc is not None
        assert cyc[0] == cyc[-1]

    def test_has_cycle(self) -> None:
        g = DependencyGraph()
        g.add_dependency("a", "b")
        g.add_dependency("b", "a")
        assert g.has_cycle()

    def test_no_cycle(self) -> None:
        g = DependencyGraph()
        g.add_dependency("a", "b")
        assert not g.has_cycle()


class TestDependencyResolver:
    def test_resolve_simple_chain(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "lib": ["1.2.0"]}
        reg.deps[("app", "1.0.0")] = [DependencyDeclaration("lib", ">=1.0.0")]
        reg.deps[("lib", "1.2.0")] = []
        r = DependencyResolver(reg)
        plan = r.resolve("app", "1.0.0")
        names = [p.name for p in plan]
        assert names.index("lib") < names.index("app")

    def test_resolve_multi_branch_order(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "x": ["1.0.0"], "y": ["1.0.0"]}
        reg.deps[("app", "1.0.0")] = [
            DependencyDeclaration("x", "*"),
            DependencyDeclaration("y", "*"),
        ]
        reg.deps[("x", "1.0.0")] = []
        reg.deps[("y", "1.0.0")] = []
        r = DependencyResolver(reg)
        plan = r.resolve("app", "1.0.0")
        names = [p.name for p in plan]
        assert names.index("x") < names.index("app")
        assert names.index("y") < names.index("app")

    def test_conflict_error_paths(self) -> None:
        reg = _r()
        reg.versions = {
            "app": ["1.0.0"],
            "left": ["1.0.0"],
            "right": ["1.0.0"],
            "shared": ["1.0.0", "2.0.0"],
        }
        reg.deps[("app", "1.0.0")] = [
            DependencyDeclaration("left", "*"),
            DependencyDeclaration("right", "*"),
        ]
        reg.deps[("left", "1.0.0")] = [DependencyDeclaration("shared", "^1.0.0")]
        reg.deps[("right", "1.0.0")] = [DependencyDeclaration("shared", "^2.0.0")]
        reg.deps[("shared", "1.0.0")] = []
        reg.deps[("shared", "2.0.0")] = []
        r = DependencyResolver(reg)
        with pytest.raises(ConflictError) as ei:
            r.resolve("app", "1.0.0")
        assert ei.value.skill == "shared"
        assert len(ei.value.path_a) >= 2
        assert len(ei.value.path_b) >= 2

    def test_transitive_conflict(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "mid": ["1.0.0"], "leaf": ["1.0.0", "2.0.0"]}
        reg.deps[("app", "1.0.0")] = [
            DependencyDeclaration("mid", "*"),
            DependencyDeclaration("leaf", "^2.0.0"),
        ]
        reg.deps[("mid", "1.0.0")] = [DependencyDeclaration("leaf", "^1.0.0")]
        reg.deps[("leaf", "1.0.0")] = []
        reg.deps[("leaf", "2.0.0")] = []
        with pytest.raises(ConflictError):
            DependencyResolver(reg).resolve("app", "1.0.0")

    def test_cyclic_manifest_graph_raises(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "a": ["1.0.0"], "b": ["1.0.0"]}
        reg.deps[("app", "1.0.0")] = [DependencyDeclaration("a", "*")]
        reg.deps[("a", "1.0.0")] = [DependencyDeclaration("b", "*")]
        reg.deps[("b", "1.0.0")] = [DependencyDeclaration("a", "*")]
        with pytest.raises(CyclicDependencyError):
            DependencyResolver(reg).resolve("app", "1.0.0")

    def test_missing_root_version(self) -> None:
        reg = _r()
        reg.versions = {"app": ["2.0.0"]}
        with pytest.raises(MissingDependencyError) as ei:
            DependencyResolver(reg).resolve("app", "1.0.0")
        assert ei.value.skill == "app"

    def test_missing_dependency_empty_registry(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"]}
        reg.deps[("app", "1.0.0")] = [DependencyDeclaration("ghost", "*")]
        with pytest.raises(MissingDependencyError) as ei:
            DependencyResolver(reg).resolve("app", "1.0.0")
        assert ei.value.skill == "ghost"

    def test_optional_unsatisfiable_skipped(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "core": ["1.0.0"]}
        reg.deps[("app", "1.0.0")] = [
            DependencyDeclaration("core", "*"),
            DependencyDeclaration("nope", "^99.0.0", optional=True),
        ]
        reg.deps[("core", "1.0.0")] = []
        plan = DependencyResolver(reg).resolve("app", "1.0.0")
        names = {p.name for p in plan}
        assert "core" in names
        assert "nope" not in names

    def test_optional_resolved_flag(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "plug": ["1.0.0"]}
        reg.deps[("app", "1.0.0")] = [DependencyDeclaration("plug", "*", optional=True)]
        reg.deps[("plug", "1.0.0")] = []
        plan = DependencyResolver(reg).resolve("app", "1.0.0")
        opt = [p for p in plan if p.name == "plug"]
        assert len(opt) == 1
        assert opt[0].optional is True

    def test_optional_second_incompatible_keeps_first_pick(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "x": ["1.0.0", "2.0.0"]}
        reg.deps[("app", "1.0.0")] = [
            DependencyDeclaration("x", "^1.0.0", optional=True),
            DependencyDeclaration("x", "^2.0.0", optional=True),
        ]
        reg.deps[("x", "1.0.0")] = []
        reg.deps[("x", "2.0.0")] = []
        plan = DependencyResolver(reg).resolve("app", "1.0.0")
        # Optional edges do not merge constraints; first satisfying pick wins.
        assert {p.version for p in plan if p.name == "x"} == {"1.0.0"}

    def test_get_reverse_dependencies(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "lib": ["1.0.0"]}
        reg.deps[("app", "1.0.0")] = [DependencyDeclaration("lib", "*")]
        reg.deps[("lib", "1.0.0")] = []
        r = DependencyResolver(reg)
        r.resolve("app", "1.0.0")
        assert r.get_reverse_dependencies("lib") == ["app"]

    def test_get_dependency_tree_shape(self) -> None:
        reg = _r()
        reg.versions = {"app": ["1.0.0"], "lib": ["1.2.0"]}
        reg.deps[("app", "1.0.0")] = [DependencyDeclaration("lib", ">=1.0.0")]
        reg.deps[("lib", "1.2.0")] = []
        tree = DependencyResolver(reg).get_dependency_tree("app", "1.0.0")
        assert tree["name"] == "app"
        assert tree["version"] == "1.0.0"
        assert len(tree["dependencies"]) == 1
        assert tree["dependencies"][0]["name"] == "lib"

    def test_check_constraint(self) -> None:
        assert DependencyResolver.check_constraint("1.5.0", ">=1.0.0,<2.0.0")

    def test_registry_reader_protocol(self) -> None:
        reg = _r()
        reg.versions = {"x": ["1.0.0"]}
        reg.deps[("x", "1.0.0")] = []
        assert isinstance(reg, RegistryReader)

    def test_resolved_dependency_dataclass(self) -> None:
        d = ResolvedDependency(name="a", version="1.0.0", optional=False)
        assert d.name == "a"
