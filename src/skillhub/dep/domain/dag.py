"""Directed Acyclic Graph for dependency topology (DS-DEP-004/006)."""

from __future__ import annotations

from graphlib import TopologicalSorter

from skillhub.dep.domain.errors import CyclicDependencyError


class DependencyGraph:
    """Build and query a DAG of skill dependencies."""

    def __init__(self) -> None:
        self._graph: dict[str, set[str]] = {}

    def add_node(self, skill: str) -> None:
        """Ensure *skill* exists in the graph (even without edges)."""
        self._graph.setdefault(skill, set())

    def add_dependency(self, skill: str, depends_on: str) -> None:
        """Record that *skill* depends on *depends_on*."""
        self._graph.setdefault(skill, set()).add(depends_on)
        self._graph.setdefault(depends_on, set())

    def find_cycle_path(self) -> list[str] | None:
        """Return one simple cycle as a vertex list (first vertex repeated at end) or None."""
        visited: set[str] = set()
        stack: list[str] = []
        in_stack: set[str] = set()

        def dfs(node: str) -> list[str] | None:
            if node in in_stack:
                idx = stack.index(node)
                return stack[idx:] + [node]
            if node in visited:
                return None
            visited.add(node)
            in_stack.add(node)
            stack.append(node)
            for nxt in sorted(self._graph.get(node, ())):
                cyc = dfs(nxt)
                if cyc is not None:
                    return cyc
            stack.pop()
            in_stack.remove(node)
            return None

        for start in sorted(self._graph.keys()):
            if start not in visited:
                cyc = dfs(start)
                if cyc is not None:
                    return cyc
        return None

    def resolve_order(self) -> list[str]:
        """Return a topologically sorted installation order.

        Raises
        ------
        CyclicDependencyError
            If the graph contains a cycle (includes ``path``).
        """
        cyc = self.find_cycle_path()
        if cyc is not None:
            raise CyclicDependencyError(
                f"Cyclic dependency: {' -> '.join(cyc)}",
                path=list(cyc),
            )
        sorter = TopologicalSorter(self._graph)
        return list(sorter.static_order())

    def has_cycle(self) -> bool:
        return self.find_cycle_path() is not None
