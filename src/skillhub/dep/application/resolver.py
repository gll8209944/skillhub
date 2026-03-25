"""Dependency resolver — DAG + semver + registry port (DS-DEP-004~008)."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import semver

if TYPE_CHECKING:
    from skillhub.dep.application.registry_port import DependencyDeclaration, RegistryReader
from skillhub.dep.domain.constraints import VersionConstraint
from skillhub.dep.domain.dag import DependencyGraph
from skillhub.dep.domain.errors import ConflictError, MissingDependencyError
from skillhub.dep.domain.semver_utils import satisfies


@dataclass(frozen=True)
class ResolvedDependency:
    """A single resolved dependency with its chosen version."""

    name: str
    version: str
    optional: bool = False


class DependencyResolver:
    """Resolve skill dependencies into an installation plan."""

    def __init__(self, registry: RegistryReader) -> None:
        self._registry = registry
        self._graph = DependencyGraph()
        self._resolved: dict[str, str] = {}
        self._merged_required: dict[str, str] = {}
        self._req_sources: dict[str, list[tuple[str, tuple[str, ...]]]] = defaultdict(list)
        self._reverse: dict[str, set[str]] = defaultdict(set)
        self._required_names: set[str] = set()
        self._optional_only: set[str] = set()

    @staticmethod
    def check_constraint(version: str, constraint: str) -> bool:
        return VersionConstraint(constraint).matches(version)

    def resolve(self, root_skill: str, root_version: str) -> list[ResolvedDependency]:
        """Topologically ordered install list for *root_skill*@*root_version*."""
        self._reset()
        root_versions = self._registry.list_versions(root_skill)
        if root_version not in root_versions:
            raise MissingDependencyError(
                f"No published version {root_version!r} for {root_skill!r}",
                skill=root_skill,
                path=(root_skill,),
            )
        self._resolved[root_skill] = root_version
        self._required_names.add(root_skill)
        self._graph.add_node(root_skill)
        queue: deque[tuple[str, str, tuple[str, ...]]] = deque()
        queue.append((root_skill, root_version, (root_skill,)))
        seen_expand: set[tuple[str, str]] = set()

        while queue:
            name, version, trail = queue.popleft()
            ev = (name, version)
            if ev in seen_expand:
                continue
            seen_expand.add(ev)
            decls = self._registry.get_dependencies(name, version)
            for decl in decls:
                if decl.optional:
                    self._process_optional(name, decl, trail, queue, seen_expand)
                else:
                    self._process_required(name, decl, trail, queue, seen_expand)

        order = self._graph.resolve_order()
        return [
            ResolvedDependency(
                name=n,
                version=self._resolved[n],
                optional=n in self._optional_only,
            )
            for n in order
            if n in self._resolved
        ]

    def get_dependency_tree(self, skill: str, version: str) -> dict[str, Any]:
        """Nested dict for *skill*@*version* (runs ``resolve`` then builds tree)."""
        self.resolve(skill, version)
        return self._build_tree(skill, version, set())

    def get_reverse_dependencies(self, skill: str) -> list[str]:
        """Direct dependents in the graph from the last ``resolve`` / ``get_dependency_tree`` call."""
        return sorted(self._reverse.get(skill, ()))

    def _reset(self) -> None:
        self._graph = DependencyGraph()
        self._resolved.clear()
        self._merged_required.clear()
        self._req_sources.clear()
        self._reverse.clear()
        self._required_names.clear()
        self._optional_only.clear()

    def _process_required(
        self,
        parent: str,
        decl: DependencyDeclaration,
        trail: tuple[str, ...],
        queue: deque[tuple[str, str, tuple[str, ...]]],
        seen_expand: set[tuple[str, str]],
    ) -> None:
        child = decl.name
        importer_path = trail
        self._required_names.add(child)
        self._optional_only.discard(child)
        self._req_sources[child].append((decl.constraint, importer_path))
        parts = [p for p, _ in self._req_sources[child]]
        merged = ",".join(parts)
        self._merged_required[child] = merged
        versions = self._registry.list_versions(child)
        if not versions:
            raise MissingDependencyError(
                f"No versions published for {child!r}",
                skill=child,
                path=importer_path + (child,),
            )
        choice = self._pick_version(versions, merged)
        if choice is None:
            if len(self._req_sources[child]) >= 2:
                first_path = self._req_sources[child][0][1]
                raise ConflictError(
                    f"Required constraints on {child!r} cannot be satisfied together: {merged!r}",
                    skill=child,
                    path_a=first_path + (child,),
                    path_b=importer_path + (child,),
                )
            raise MissingDependencyError(
                f"No version of {child!r} satisfies {merged!r}",
                skill=child,
                path=importer_path + (child,),
            )
        prev = self._resolved.get(child)
        self._resolved[child] = choice
        self._graph.add_dependency(parent, child)
        self._reverse[child].add(parent)
        if prev is not None and prev != choice:
            seen_expand.discard((child, prev))
        child_trail = importer_path + (child,)
        queue.append((child, choice, child_trail))

    def _process_optional(
        self,
        parent: str,
        decl: DependencyDeclaration,
        trail: tuple[str, ...],
        queue: deque[tuple[str, str, tuple[str, ...]]],
        seen_expand: set[tuple[str, str]],
    ) -> None:
        child = decl.name
        if child in self._required_names:
            self._graph.add_dependency(parent, child)
            self._reverse[child].add(parent)
            return
        versions = self._registry.list_versions(child)
        if not versions:
            return
        choice = self._pick_version(versions, decl.constraint)
        if choice is None:
            return
        prev = self._resolved.get(child)
        if prev is not None and prev != choice:
            self._graph.add_dependency(parent, child)
            self._reverse[child].add(parent)
            return
        self._optional_only.add(child)
        self._resolved[child] = choice
        self._graph.add_dependency(parent, child)
        self._reverse[child].add(parent)
        child_trail = trail + (child,)
        queue.append((child, choice, child_trail))

    @staticmethod
    def _pick_version(candidates: list[str], merged: str) -> str | None:
        try:
            ordered = sorted(candidates, key=semver.Version.parse, reverse=True)
        except ValueError:
            ordered = sorted(candidates, reverse=True)
        for v in ordered:
            if satisfies(v, merged):
                return v
        return None

    def _build_tree(self, name: str, version: str, visiting: set[tuple[str, str]]) -> dict[str, Any]:
        key = (name, version)
        if key in visiting:
            return {
                "name": name,
                "version": version,
                "dependencies": [],
                "optional_dependencies": [],
                "cycle": True,
            }
        visiting.add(key)
        req_nodes: list[dict[str, Any]] = []
        opt_nodes: list[dict[str, Any]] = []
        for decl in self._registry.get_dependencies(name, version):
            if decl.optional:
                cv = self._resolved.get(decl.name)
                if cv is None:
                    continue
                opt_nodes.append(self._build_tree(decl.name, cv, set(visiting)))
            else:
                cv = self._resolved.get(decl.name)
                if cv is None:
                    continue
                req_nodes.append(self._build_tree(decl.name, cv, set(visiting)))
        visiting.remove(key)
        return {
            "name": name,
            "version": version,
            "dependencies": req_nodes,
            "optional_dependencies": opt_nodes,
        }
