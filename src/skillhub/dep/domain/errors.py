"""Domain errors for dependency resolution (cycles, conflicts, missing deps)."""

from __future__ import annotations


class CyclicDependencyError(Exception):
    """Graph contains a cycle; ``path`` lists vertices on one directed cycle (closed)."""

    def __init__(self, message: str, *, path: list[str]) -> None:
        super().__init__(message)
        self.path = path


class ConflictError(Exception):
    """Two or more required constraints cannot be satisfied by any single version."""

    def __init__(
        self,
        message: str,
        *,
        skill: str,
        path_a: tuple[str, ...],
        path_b: tuple[str, ...],
    ) -> None:
        super().__init__(message)
        self.skill = skill
        self.path_a = path_a
        self.path_b = path_b


class MissingDependencyError(Exception):
    """No published version satisfies merged required constraints (or skill unknown)."""

    def __init__(self, message: str, *, skill: str, path: tuple[str, ...]) -> None:
        super().__init__(message)
        self.skill = skill
        self.path = path
