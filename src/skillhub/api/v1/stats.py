"""Download statistics API endpoints (SH-09)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.api.deps import get_cache, get_session
from skillhub.auth.dependencies import get_current_user, require_role
from skillhub.auth.models import Principal, Role
from skillhub.core.cache import CacheAdapter
from skillhub.schemas.stats import RecordDownloadRequest, RecordDownloadResponse
from skillhub.services.stats_service import StatsService

router = APIRouter(tags=["stats"])


def _get_service(
    session: AsyncSession = Depends(get_session),
    cache: CacheAdapter | None = Depends(get_cache),
) -> StatsService:
    return StatsService(session=session, cache=cache)


@router.post(
    "/download-logs",
    status_code=status.HTTP_201_CREATED,
    response_model=RecordDownloadResponse,
)
async def record_download_log(
    _user: Annotated[Principal, Depends(require_role(Role.DEVELOPER))],
    body: RecordDownloadRequest,
    svc: StatsService = Depends(_get_service),
) -> RecordDownloadResponse:
    """Record a download event (DEVELOPER+). Non-idempotent: one row per call. See SH-21."""
    ok = await svc.record_download(
        body.skill_name,
        body.version,
        principal=_user,
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill not found",
        )
    return RecordDownloadResponse(skill_name=body.skill_name, version=body.version)


@router.get("/stats/top")
async def top_skills(
    limit: int = Query(default=20, ge=1, le=100),
    svc: StatsService = Depends(_get_service),
) -> dict[str, Any]:
    items = await svc.get_top_skills(limit=limit)
    return {"items": items, "limit": limit}


@router.get("/stats/trends")
async def download_trends(
    _user: Annotated[Principal, Depends(get_current_user)],
    days: int = Query(default=30, ge=1, le=365),
    svc: StatsService = Depends(_get_service),
) -> dict[str, Any]:
    """Time-series download counts per UTC day (authenticated)."""
    trends = await svc.get_download_trends(days=days)
    return {"trends": trends, "days": days}
