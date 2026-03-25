"""Orchestrate the install workflow: resolve → download → extract → register."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from skillhub_cli.domain.install import InstallPlan, InstalledRecord, ResolvedPackage
from skillhub_cli.infrastructure.agent_layout import AgentLayoutAdapter
from skillhub_cli.infrastructure.artifact_fetcher import ArtifactFetcher
from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.infrastructure.resolve_client import ResolveClient


class InstallUseCase:
    def __init__(
        self,
        resolver: ResolveClient,
        fetcher: ArtifactFetcher,
        layout: AgentLayoutAdapter,
        registry: InstallRegistry,
    ) -> None:
        self._resolver = resolver
        self._fetcher = fetcher
        self._layout = layout
        self._registry = registry

    def execute(
        self,
        name: str,
        version: str | None,
        agent: str,
        skip_deps: bool,
        project_dir: Path,
    ) -> list[str]:
        if skip_deps:
            plan = InstallPlan(
                target=ResolvedPackage(name=name, version=version or "latest"),
            )
        else:
            plan = self._resolver.resolve(name, version)

        installed_names: list[str] = []
        dep_names = [p.name for p in plan.dependencies]

        for pkg in plan.all_packages:
            target_dir = self._layout.install_path(project_dir, pkg.name, agent)
            data = self._fetcher.download_verified(pkg.name, pkg.version)
            self._layout.extract(data, target_dir)

            record = InstalledRecord(
                name=pkg.name,
                version=pkg.version,
                agent_type=agent,
                installed_at=datetime.now(timezone.utc).isoformat(),
                dependencies=dep_names if pkg.name == name else [],
            )
            self._registry.add(project_dir, record)
            installed_names.append(pkg.name)

        return installed_names
