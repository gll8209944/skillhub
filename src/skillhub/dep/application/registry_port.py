"""Injectable registry port (DS-DEP-008) — no HTTP/DB in this layer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class DependencyDeclaration:
    """One directed dependency edge from a concrete (skill, version) manifest."""

    name: str
    constraint: str
    optional: bool = False


@runtime_checkable
class RegistryReader(Protocol):
    """Provides published versions and dependency edges for resolution."""

    def list_versions(self, name: str) -> list[str]:
        """All published versions for *name* (any order; resolver picks best)."""
        ...

    def get_dependencies(self, name: str, version: str) -> list[DependencyDeclaration]:
        """Required and optional dependencies for an exact version."""
        ...

    def list_reverse_dependents(self, name: str) -> list[str]:
        """Skills that declare a **required** dependency on *name* (registry index)."""
        ...
