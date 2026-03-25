"""Skill CRUD API endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.api.deps import get_cache, get_session, get_storage
from skillhub.auth.dependencies import get_current_user_optional, require_role
from skillhub.auth.models import Principal, Role
from skillhub.core.cache import CacheAdapter
from skillhub.core.storage import StorageAdapter
from skillhub.schemas.skill import (
    CreateSkillRequest,
    PaginatedSkillsResponse,
    SearchParams,
    SkillDetailResponse,
    SkillSummaryResponse,
    UpdateSkillRequest,
)
from skillhub.services.skill_service import SkillService

router = APIRouter(tags=["skills"])


def _get_service(
    session: AsyncSession = Depends(get_session),
    storage: StorageAdapter = Depends(get_storage),
    cache: CacheAdapter | None = Depends(get_cache),
) -> SkillService:
    return SkillService(session=session, storage=storage, cache=cache)


@router.post("/skills", status_code=201, response_model=SkillSummaryResponse)
async def create_skill(
    req: CreateSkillRequest,
    svc: SkillService = Depends(_get_service),
    user: Principal = Depends(require_role(Role.DEVELOPER)),
) -> SkillSummaryResponse:
    return await svc.create_skill(req, user)


@router.get("/skills", response_model=PaginatedSkillsResponse)
async def list_skills(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    tags: str | None = Query(default=None),
    sort: str = Query(default="downloads"),
    order: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    owner: str | None = Query(default=None, description="Use 'me' for current user's skills"),
    maybe_user: Annotated[Principal | None, Depends(get_current_user_optional)] = None,
    svc: SkillService = Depends(_get_service),
) -> PaginatedSkillsResponse:
    if owner is not None and owner != "me":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid owner; only 'me' is allowed",
        )
    if owner == "me" and maybe_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
    params = SearchParams(
        q=q,
        category=category,
        tags=tag_list,
        sort=sort,
        order=order,
        page=page,
        size=size,
    )
    owner_principal = maybe_user if owner == "me" else None
    return await svc.search_skills(params, owner_principal=owner_principal)


@router.get("/skills/{name:path}", response_model=SkillDetailResponse)
async def get_skill(
    name: str,
    svc: SkillService = Depends(_get_service),
) -> SkillDetailResponse:
    return await svc.get_skill(name)


@router.patch("/skills/{name:path}", response_model=SkillSummaryResponse)
async def update_skill(
    name: str,
    req: UpdateSkillRequest,
    svc: SkillService = Depends(_get_service),
    _user: Principal = Depends(require_role(Role.DEVELOPER)),
) -> SkillSummaryResponse:
    return await svc.update_skill(name, req)
