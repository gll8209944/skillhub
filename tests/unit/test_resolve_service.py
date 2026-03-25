"""Unit tests for InMemoryRegistryReader and ResolveService (SH-09)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from skillhub.dep.application.registry_port import DependencyDeclaration
from skillhub.dep.domain.errors import MissingDependencyError
from skillhub.dep.infrastructure.db_registry import InMemoryRegistryReader
from skillhub.services.resolve_service import ResolveService


def _make_reader(
    versions: dict[str, list[str]],
    deps: dict[tuple[str, str], list[DependencyDeclaration]] | None = None,
    reverse: dict[str, list[str]] | None = None,
) -> InMemoryRegistryReader:
    return InMemoryRegistryReader(versions, deps or {}, reverse or {})


class TestInMemoryRegistryReader:
    def test_list_versions(self) -> None:
        reader = _make_reader({"foo": ["1.0.0", "2.0.0"]})
        assert reader.list_versions("foo") == ["1.0.0", "2.0.0"]
        assert reader.list_versions("bar") == []

    def test_get_dependencies(self) -> None:
        decl = DependencyDeclaration("bar", ">=1.0.0")
        reader = _make_reader(
            {"foo": ["1.0.0"]},
            {("foo", "1.0.0"): [decl]},
        )
        result = reader.get_dependencies("foo", "1.0.0")
        assert len(result) == 1
        assert result[0].name == "bar"
        assert reader.get_dependencies("foo", "9.9.9") == []

    def test_list_reverse_dependents(self) -> None:
        reader = _make_reader(
            {"foo": ["1.0.0"]},
            reverse={"bar": ["foo"]},
        )
        assert reader.list_reverse_dependents("bar") == ["foo"]
        assert reader.list_reverse_dependents("unknown") == []

    def test_returns_copies_not_originals(self) -> None:
        reader = _make_reader({"x": ["1.0.0"]})
        v1 = reader.list_versions("x")
        v1.append("hacked")
        assert reader.list_versions("x") == ["1.0.0"]


class TestResolveService:
    @pytest.mark.anyio
    async def test_resolve_simple_chain(self) -> None:
        reader = _make_reader(
            versions={"app": ["1.0.0"], "lib": ["2.0.0"]},
            deps={
                ("app", "1.0.0"): [DependencyDeclaration("lib", ">=1.0.0")],
                ("lib", "2.0.0"): [],
            },
        )
        svc = ResolveService(session=AsyncMock())
        with patch(
            "skillhub.services.resolve_service.build_registry_reader",
            return_value=reader,
        ):
            result = await svc.resolve("app", "1.0.0")
        assert result.total == 2
        names = [item.name for item in result.install_order]
        assert names.index("lib") < names.index("app")

    @pytest.mark.anyio
    async def test_resolve_missing_version_raises(self) -> None:
        reader = _make_reader(versions={"app": ["2.0.0"]})
        svc = ResolveService(session=AsyncMock())
        with patch(
            "skillhub.services.resolve_service.build_registry_reader",
            return_value=reader,
        ):
            with pytest.raises(MissingDependencyError):
                await svc.resolve("app", "1.0.0")

    @pytest.mark.anyio
    async def test_get_dependency_tree(self) -> None:
        reader = _make_reader(
            versions={"app": ["1.0.0"], "lib": ["1.0.0"]},
            deps={
                ("app", "1.0.0"): [DependencyDeclaration("lib", "*")],
                ("lib", "1.0.0"): [],
            },
        )
        svc = ResolveService(session=AsyncMock())
        with patch(
            "skillhub.services.resolve_service.build_registry_reader",
            return_value=reader,
        ):
            tree = await svc.get_dependency_tree("app", "1.0.0")
        assert tree["name"] == "app"
        assert len(tree["dependencies"]) == 1
        assert tree["dependencies"][0]["name"] == "lib"

    @pytest.mark.anyio
    async def test_get_reverse_dependencies(self) -> None:
        reader = _make_reader(
            versions={"lib": ["1.0.0"]},
            reverse={"lib": ["app", "cli"]},
        )
        svc = ResolveService(session=AsyncMock())
        with patch(
            "skillhub.services.resolve_service.build_registry_reader",
            return_value=reader,
        ):
            result = await svc.get_reverse_dependencies("lib")
        assert result == ["app", "cli"]

    @pytest.mark.anyio
    async def test_resolve_no_deps(self) -> None:
        """Root with zero deps still appears in the install plan."""
        reader = _make_reader(
            versions={"solo": ["1.0.0"]},
            deps={("solo", "1.0.0"): []},
        )
        svc = ResolveService(session=AsyncMock())
        with patch(
            "skillhub.services.resolve_service.build_registry_reader",
            return_value=reader,
        ):
            result = await svc.resolve("solo", "1.0.0")
        assert result.total == 1
        assert result.install_order[0].name == "solo"
