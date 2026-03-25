"""Repository for Skill and SkillVersion persistence."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from skillhub.models.dependency import SkillDependency
from skillhub.models.skill import Skill, SkillVersion
from skillhub.models.tag import Tag


class SkillRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_skill(self, skill: Skill) -> Skill:
        self._session.add(skill)
        await self._session.flush()
        return skill

    async def get_by_name(self, name: str) -> Skill | None:
        stmt = (
            select(Skill)
            .where(Skill.name == name)
            .options(
                selectinload(Skill.versions),
                selectinload(Skill.tags),
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_skill(self, skill: Skill, **kwargs: object) -> Skill:
        for key, value in kwargs.items():
            setattr(skill, key, value)
        await self._session.flush()
        return skill

    async def create_version(self, version: SkillVersion) -> SkillVersion:
        self._session.add(version)
        await self._session.flush()
        return version

    async def version_exists(self, skill_id: uuid.UUID, version: str) -> bool:
        stmt = select(
            select(SkillVersion)
            .where(SkillVersion.skill_id == skill_id, SkillVersion.version == version)
            .exists()
        )
        result = await self._session.execute(stmt)
        return bool(result.scalar())

    async def get_version(
        self, skill_id: uuid.UUID, version: str
    ) -> SkillVersion | None:
        stmt = (
            select(SkillVersion)
            .where(SkillVersion.skill_id == skill_id, SkillVersion.version == version)
            .options(selectinload(SkillVersion.dependencies))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_dependencies(self, deps: list[SkillDependency]) -> None:
        self._session.add_all(deps)
        await self._session.flush()

    async def search_skills(
        self,
        q: str | None,
        category: str | None = None,
        tags: list[str] | None = None,
        sort: str = "downloads",
        order: str = "desc",
        page: int = 1,
        size: int = 20,
        author_id: uuid.UUID | None = None,
    ) -> tuple[list[Skill], int]:
        stmt = select(Skill).options(selectinload(Skill.tags))
        count_stmt = select(func.count()).select_from(Skill)

        dialect = self._session.bind.dialect.name if self._session.bind else "postgresql"

        if q:
            if dialect == "postgresql":
                ts_query = func.plainto_tsquery("english", q)
                stmt = stmt.where(Skill.search_vector.op("@@")(ts_query))
                count_stmt = count_stmt.where(Skill.search_vector.op("@@")(ts_query))
            else:
                like_pattern = f"%{q}%"
                stmt = stmt.where(
                    Skill.name.ilike(like_pattern) | Skill.description.ilike(like_pattern)
                )
                count_stmt = count_stmt.where(
                    Skill.name.ilike(like_pattern) | Skill.description.ilike(like_pattern)
                )

        if category:
            stmt = stmt.where(Skill.category == category)
            count_stmt = count_stmt.where(Skill.category == category)

        if tags:
            stmt = stmt.where(Skill.tags.any(Tag.name.in_(tags)))
            count_stmt = count_stmt.where(Skill.tags.any(Tag.name.in_(tags)))

        if author_id is not None:
            stmt = stmt.where(Skill.author_id == author_id)
            count_stmt = count_stmt.where(Skill.author_id == author_id)

        sort_columns = {
            "downloads": Skill.download_count,
            "updated": Skill.updated_at,
            "name": Skill.name,
        }
        sort_col = sort_columns.get(sort, Skill.download_count)

        if sort == "relevance" and q and dialect == "postgresql":
            ts_query = func.plainto_tsquery("english", q)
            rank = func.ts_rank(Skill.search_vector, ts_query)
            sort_expr = rank.desc() if order == "desc" else rank.asc()
        else:
            sort_expr = sort_col.desc() if order == "desc" else sort_col.asc()

        stmt = stmt.order_by(sort_expr)

        total_result = await self._session.execute(count_stmt)
        total = total_result.scalar() or 0

        offset = (page - 1) * size
        stmt = stmt.offset(offset).limit(size)
        result = await self._session.execute(stmt)
        skills = list(result.scalars().all())

        return skills, total

    async def get_or_create_tags(self, tag_names: list[str]) -> list[Tag]:
        if not tag_names:
            return []
        tags: list[Tag] = []
        for name in tag_names:
            stmt = select(Tag).where(Tag.name == name)
            result = await self._session.execute(stmt)
            tag = result.scalar_one_or_none()
            if tag is None:
                tag = Tag(name=name)
                self._session.add(tag)
                await self._session.flush()
            tags.append(tag)
        return tags
