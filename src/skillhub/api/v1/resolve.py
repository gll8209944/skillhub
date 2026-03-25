"""Dependency resolution API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.api.deps import get_session
from skillhub.schemas.resolve import (
    DependencyTreeResponse,
    ResolveRequest,
    ResolveResponse,
    ReverseDepsResponse,
)
from skillhub.services.resolve_service import ResolveService

router = APIRouter(tags=["resolve"])


def _get_service(session: AsyncSession = Depends(get_session)) -> ResolveService:
    return ResolveService(session=session)


@router.post("/resolve", response_model=ResolveResponse)
async def resolve_dependencies(
    req: ResolveRequest,
    svc: ResolveService = Depends(_get_service),
) -> ResolveResponse:
    return await svc.resolve(req.skill, req.version)


@router.get("/skills/{name:path}/deps", response_model=DependencyTreeResponse)
async def get_dependency_tree(
    name: str,
    version: str = Query(..., description="Exact version to inspect"),
    svc: ResolveService = Depends(_get_service),
) -> DependencyTreeResponse:
    tree = await svc.get_dependency_tree(name, version)
    return DependencyTreeResponse(tree=tree)


@router.get("/skills/{name:path}/rdeps", response_model=ReverseDepsResponse)
async def get_reverse_dependencies(
    name: str,
    svc: ResolveService = Depends(_get_service),
) -> ReverseDepsResponse:
    dependents = await svc.get_reverse_dependencies(name)
    return ReverseDepsResponse(skill=name, dependents=dependents)
