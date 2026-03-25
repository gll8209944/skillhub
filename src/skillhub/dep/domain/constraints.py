"""VersionConstraint value object (DS-DEP-005)."""

from __future__ import annotations

from dataclasses import dataclass

from skillhub.dep.domain import semver_utils


@dataclass(frozen=True)
class VersionConstraint:
    """Immutable constraint string; matching delegates to semver_utils."""

    raw: str

    def matches(self, version: str) -> bool:
        return semver_utils.satisfies(version, self.raw)

    def __str__(self) -> str:
        return self.raw
