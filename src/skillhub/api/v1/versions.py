"""Version publish and detail API endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Header, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.api.deps import get_cache, get_session, get_storage
from skillhub.auth.dependencies import require_download_principal, require_role
from skillhub.auth.models import Principal, Role
from skillhub.core.cache import CacheAdapter
from skillhub.core.exceptions import InvalidPackageError
from skillhub.core.storage import StorageAdapter
from skillhub.schemas.version import PublishVersionResponse, VersionDetailResponse
from skillhub.services.skill_service import SkillService
from skillhub.services.stats_service import StatsService

router = APIRouter(tags=["versions"])

MAX_UPLOAD_SIZE = 50 * 1024 * 1024  # 50 MB


def _get_service(
    session: AsyncSession = Depends(get_session),
    storage: StorageAdapter = Depends(get_storage),
    cache: CacheAdapter | None = Depends(get_cache),
) -> SkillService:
    return SkillService(session=session, storage=storage, cache=cache)


def _get_stats_service(
    session: AsyncSession = Depends(get_session),
    cache: CacheAdapter | None = Depends(get_cache),
) -> StatsService:
    return StatsService(session=session, cache=cache)


@router.post(
    "/skills/{name:path}/versions",
    status_code=201,
    response_model=PublishVersionResponse,
)
async def publish_version(
    name: str,
    file: UploadFile,
    changelog: str = Form(""),
    svc: SkillService = Depends(_get_service),
    _user: Principal = Depends(require_role(Role.DEVELOPER)),
) -> PublishVersionResponse:
    file_bytes = await file.read()
    if len(file_bytes) > MAX_UPLOAD_SIZE:
        raise InvalidPackageError(
            f"File exceeds maximum size of {MAX_UPLOAD_SIZE // (1024 * 1024)} MB"
        )
    return await svc.publish_version(name, file_bytes, changelog)


@router.get("/skills/{name:path}/versions/{version}/download")
async def download_version(
    name: str,
    version: str,
    svc: SkillService = Depends(_get_service),
    stats: StatsService = Depends(_get_stats_service),
    _user: Principal = Depends(require_download_principal),
    x_skillhub_agent: Annotated[str | None, Header(alias="X-SkillHub-Agent")] = None,
) -> dict[str, str]:
    url = await svc.download_version(name, version)
    agent_type = (
        x_skillhub_agent
        if x_skillhub_agent
        in ("cli", "web", "cursor", "claude_code", "internal")
        else "web"
    )
    await stats.record_download(
        name,
        version,
        agent_type=agent_type,
        principal=_user,
    )
    return {"download_url": url}


@router.get(
    "/skills/{name:path}/versions/{version}",
    response_model=VersionDetailResponse,
)
async def get_version(
    name: str,
    version: str,
    svc: SkillService = Depends(_get_service),
) -> VersionDetailResponse:
    return await svc.get_version(name, version)
