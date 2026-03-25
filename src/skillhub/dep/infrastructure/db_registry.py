"""DB-backed RegistryReader — preloads version/dependency data for sync resolution."""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from skillhub.dep.application.registry_port import DependencyDeclaration, RegistryReader
from skillhub.models.dependency import SkillDependency
from skillhub.models.skill import Skill, SkillVersion

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class InMemoryRegistryReader:
    """Sync RegistryReader backed by pre-loaded in-memory dicts."""

    def __init__(
        self,
        versions_map: dict[str, list[str]],
        deps_map: dict[tuple[str, str], list[DependencyDeclaration]],
        reverse_map: dict[str, list[str]],
    ) -> None:
        self._versions = versions_map
        self._deps = deps_map
        self._reverse = reverse_map

    def list_versions(self, name: str) -> list[str]:
        return list(self._versions.get(name, []))

    def get_dependencies(self, name: str, version: str) -> list[DependencyDeclaration]:
        return list(self._deps.get((name, version), []))

    def list_reverse_dependents(self, name: str) -> list[str]:
        return list(self._reverse.get(name, []))


async def build_registry_reader(session: AsyncSession) -> InMemoryRegistryReader:
    """Preload all skills/versions/deps from DB into an in-memory RegistryReader."""
    skills_stmt = (
        select(Skill)
        .options(
            selectinload(Skill.versions).selectinload(SkillVersion.dependencies),
        )
    )
    result = await session.execute(skills_stmt)
    skills: list[Skill] = list(result.scalars().all())

    versions_map: dict[str, list[str]] = {}
    deps_map: dict[tuple[str, str], list[DependencyDeclaration]] = {}
    reverse_map: dict[str, list[str]] = defaultdict(list)

    for skill in skills:
        ver_list = [v.version for v in skill.versions]
        versions_map[skill.name] = ver_list

        for ver in skill.versions:
            decls: list[DependencyDeclaration] = []
            for dep in ver.dependencies:
                decls.append(
                    DependencyDeclaration(
                        name=dep.dependency_skill_name,
                        constraint=dep.version_constraint,
                        optional=dep.is_optional,
                    )
                )
                if not dep.is_optional:
                    if skill.name not in reverse_map[dep.dependency_skill_name]:
                        reverse_map[dep.dependency_skill_name].append(skill.name)
            deps_map[(skill.name, ver.version)] = decls

    return InMemoryRegistryReader(
        versions_map=versions_map,
        deps_map=deps_map,
        reverse_map=dict(reverse_map),
    )
