"""Application service for download statistics."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.auth.models import Principal
from skillhub.core.cache import CacheAdapter
from skillhub.models.download import DownloadLog
from skillhub.models.skill import Skill
from skillhub.repositories.user_repo import UserRepository

logger = structlog.get_logger()


class StatsService:
    def __init__(
        self,
        session: AsyncSession,
        cache: CacheAdapter | None = None,
    ) -> None:
        self._session = session
        self._cache = cache

    async def record_download(
        self,
        skill_name: str,
        version: str,
        agent_type: str = "cli",
        ip_hash: str = "",
        principal: Principal | None = None,
    ) -> bool:
        """Persist a download log row and bump skill.download_count.

        Returns False when no ``Skill`` row exists for ``skill_name`` (caller may map to HTTP 404).
        """
        skill_stmt = select(Skill).where(Skill.name == skill_name)
        result = await self._session.execute(skill_stmt)
        skill = result.scalar_one_or_none()
        if skill is None:
            logger.warning("download_record_skip", reason="skill_not_found", name=skill_name)
            return False

        user_id = None
        if principal is not None:
            user_repo = UserRepository(self._session)
            user_row = await user_repo.ensure_from_principal(principal)
            user_id = user_row.id

        log = DownloadLog(
            skill_id=skill.id,
            version=version,
            agent_type=agent_type,
            ip_hash=ip_hash,
            user_id=user_id,
        )
        self._session.add(log)

        skill.download_count = (skill.download_count or 0) + 1
        await self._session.flush()
        await self._session.commit()

        if self._cache:
            await self._cache.delete_pattern("stats:top:*")
            await self._cache.delete_pattern("stats:trends:*")

        logger.info("download_recorded", skill=skill_name, version=version)
        return True

    async def get_top_skills(self, limit: int = 20) -> list[dict]:
        if self._cache:
            cache_key = f"stats:top:{limit}"
            cached = await self._cache.get(cache_key)
            if cached is not None:
                return json.loads(cached)

        stmt = (
            select(
                Skill.name,
                Skill.display_name,
                Skill.download_count,
                Skill.latest_version,
            )
            .order_by(Skill.download_count.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        rows = result.all()

        top_list = [
            {
                "name": row.name,
                "display_name": row.display_name,
                "download_count": row.download_count,
                "latest_version": row.latest_version,
            }
            for row in rows
        ]

        if self._cache:
            cache_key = f"stats:top:{limit}"
            await self._cache.set(cache_key, json.dumps(top_list, default=str), ttl=120)

        return top_list

    @staticmethod
    def _day_key(day_val: object) -> str:
        if isinstance(day_val, datetime):
            return day_val.date().isoformat()
        if isinstance(day_val, date):
            return day_val.isoformat()
        return str(day_val)

    async def get_download_trends(self, days: int) -> list[dict[str, object]]:
        """UTC calendar-day buckets over the last *days* days (inclusive of today)."""
        if self._cache:
            cache_key = f"stats:trends:{days}"
            cached = await self._cache.get(cache_key)
            if cached is not None:
                return json.loads(cached)

        now = datetime.now(UTC)
        end_d = now.date()
        start_d = end_d - timedelta(days=days - 1)
        start_dt = datetime.combine(start_d, datetime.min.time(), tzinfo=UTC)

        # func.date() works on PostgreSQL + SQLite (tests); avoids cast+Date ORM processor issues.
        day_col = func.date(DownloadLog.downloaded_at).label("day")
        stmt = (
            select(day_col, func.count(DownloadLog.id).label("downloads"))
            .where(DownloadLog.downloaded_at >= start_dt)
            .group_by(day_col)
            .order_by(day_col)
        )
        result = await self._session.execute(stmt)
        counts: dict[str, int] = {}
        for row in result.all():
            counts[self._day_key(row.day)] = int(row.downloads or 0)

        trends: list[dict[str, object]] = []
        d = start_d
        while d <= end_d:
            trends.append(
                {
                    "date": d.isoformat(),
                    "downloads": int(counts.get(d.isoformat(), 0)),
                }
            )
            d += timedelta(days=1)

        if self._cache:
            cache_key = f"stats:trends:{days}"
            await self._cache.set(cache_key, json.dumps(trends), ttl=120)

        return trends
