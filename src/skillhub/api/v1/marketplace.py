"""Marketplace index API endpoint (SH-09)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.api.deps import get_session
from skillhub.schemas.marketplace import MarketplaceResponse
from skillhub.services.marketplace_service import MarketplaceService

router = APIRouter(tags=["marketplace"])


def _get_service(session: AsyncSession = Depends(get_session)) -> MarketplaceService:
    return MarketplaceService(session=session)


@router.get("/marketplace.json", response_model=MarketplaceResponse)
async def marketplace_index(
    svc: MarketplaceService = Depends(_get_service),
) -> MarketplaceResponse:
    return await svc.generate()
