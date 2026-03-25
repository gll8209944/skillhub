"""Domain models for skill installation."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ResolvedPackage:
    """A single package resolved for installation."""

    name: str
    version: str
    sha256: str = ""


@dataclass(frozen=True)
class InstallPlan:
    """Topologically ordered install plan: dependencies first, target last."""

    target: ResolvedPackage
    dependencies: list[ResolvedPackage] = field(default_factory=list)

    @property
    def all_packages(self) -> list[ResolvedPackage]:
        return list(self.dependencies) + [self.target]


@dataclass
class InstalledRecord:
    """Persisted record of an installed skill."""

    name: str
    version: str
    agent_type: str
    installed_at: str
    dependencies: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "version": self.version,
            "agent_type": self.agent_type,
            "installed_at": self.installed_at,
            "dependencies": self.dependencies,
        }

    @classmethod
    def from_dict(cls, data: dict) -> InstalledRecord:
        return cls(
            name=data["name"],
            version=data["version"],
            agent_type=data["agent_type"],
            installed_at=data["installed_at"],
            dependencies=data.get("dependencies", []),
        )
