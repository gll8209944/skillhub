"""Application service for dependency resolution."""

from __future__ import annotations

from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.dep.application.resolver import DependencyResolver, ResolvedDependency
from skillhub.dep.infrastructure.db_registry import build_registry_reader
from skillhub.schemas.resolve import ResolvedItem, ResolveResponse

logger = structlog.get_logger()


class ResolveService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def resolve(self, skill: str, version: str) -> ResolveResponse:
        registry = await build_registry_reader(self._session)
        resolver = DependencyResolver(registry)
        resolved: list[ResolvedDependency] = resolver.resolve(skill, version)
        items = [
            ResolvedItem(name=r.name, version=r.version, optional=r.optional)
            for r in resolved
        ]
        return ResolveResponse(install_order=items, total=len(items))

    async def get_dependency_tree(self, skill: str, version: str) -> dict[str, Any]:
        registry = await build_registry_reader(self._session)
        resolver = DependencyResolver(registry)
        return resolver.get_dependency_tree(skill, version)

    async def get_reverse_dependencies(self, skill: str) -> list[str]:
        registry = await build_registry_reader(self._session)
        return registry.list_reverse_dependents(skill)
