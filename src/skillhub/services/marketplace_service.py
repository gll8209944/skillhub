"""Application service for marketplace registry generation."""

from __future__ import annotations

from datetime import UTC, datetime

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from skillhub.models.skill import Skill
from skillhub.schemas.marketplace import MarketplaceResponse, MarketplaceSkill

logger = structlog.get_logger()


class MarketplaceService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def generate(self) -> MarketplaceResponse:
        stmt = (
            select(Skill)
            .where(Skill.latest_version.isnot(None))
            .options(selectinload(Skill.tags))
            .order_by(Skill.download_count.desc())
        )
        result = await self._session.execute(stmt)
        skills = list(result.scalars().all())

        items = [
            MarketplaceSkill(
                name=s.name,
                namespace=s.namespace,
                display_name=s.display_name,
                description=s.description,
                category=s.category,
                latest_version=s.latest_version,
                download_count=s.download_count,
                tags=[t.name for t in s.tags],
            )
            for s in skills
        ]
        return MarketplaceResponse(
            skills=items,
            generated_at=datetime.now(UTC),
        )
