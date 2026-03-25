"""Application service orchestrating Skill CRUD and version publishing."""

from __future__ import annotations

from datetime import UTC, datetime
import uuid

import math

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.core.cache import CacheAdapter
from skillhub.core.exceptions import (
    SkillAlreadyExistsError,
    SkillNotFoundError,
    VersionConflictError,
)
from skillhub.core.storage import StorageAdapter
from skillhub.models.dependency import SkillDependency
from skillhub.models.skill import Skill, SkillVersion
from skillhub.pkg.application.upload_validator import UploadValidator
from skillhub.repositories.skill_repo import SkillRepository
from skillhub.repositories.user_repo import UserRepository
from skillhub.auth.models import Principal
from skillhub.schemas.skill import (
    CreateSkillRequest,
    PaginatedSkillsResponse,
    SearchParams,
    SkillDetailResponse,
    SkillSummaryResponse,
    UpdateSkillRequest,
    VersionSummary,
)
from skillhub.schemas.version import (
    DependencyInfo,
    PublishVersionResponse,
    VersionDetailResponse,
)

logger = structlog.get_logger()


class SkillService:
    def __init__(
        self,
        session: AsyncSession,
        storage: StorageAdapter,
        cache: CacheAdapter | None = None,
    ) -> None:
        self._session = session
        self._repo = SkillRepository(session)
        self._user_repo = UserRepository(session)
        self._storage = storage
        self._cache = cache
        self._validator = UploadValidator()

    async def create_skill(
        self, req: CreateSkillRequest, principal: Principal
    ) -> SkillSummaryResponse:
        existing = await self._repo.get_by_name(req.name)
        if existing is not None:
            raise SkillAlreadyExistsError(req.name)

        display_name = req.display_name or req.name.replace("-", " ").title()

        tags = await self._repo.get_or_create_tags(req.tags)
        owner = await self._user_repo.ensure_from_principal(principal)
        skill = Skill(
            name=req.name,
            namespace=req.namespace,
            display_name=display_name,
            description=req.description,
            category=req.category,
            tags=tags,
            author_id=owner.id,
        )
        await self._repo.create_skill(skill)
        await self._session.commit()
        await self._session.refresh(skill)
        logger.info("skill_created", name=req.name)
        return self._to_summary(skill)

    async def get_skill(self, name: str) -> SkillDetailResponse:
        skill = await self._repo.get_by_name(name)
        if skill is None:
            raise SkillNotFoundError(name)
        return self._to_detail(skill)

    async def update_skill(
        self, name: str, req: UpdateSkillRequest
    ) -> SkillSummaryResponse:
        skill = await self._repo.get_by_name(name)
        if skill is None:
            raise SkillNotFoundError(name)

        updates: dict[str, object] = {}
        if req.display_name is not None:
            updates["display_name"] = req.display_name
        if req.description is not None:
            updates["description"] = req.description
        if req.category is not None:
            updates["category"] = req.category
        if req.tags is not None:
            tags = await self._repo.get_or_create_tags(req.tags)
            skill.tags = tags

        if updates:
            await self._repo.update_skill(skill, **updates)
        await self._session.commit()
        await self._session.refresh(skill)
        logger.info("skill_updated", name=name)
        return self._to_summary(skill)

    async def publish_version(
        self, name: str, file_bytes: bytes, changelog: str = ""
    ) -> PublishVersionResponse:
        validated = self._validator.validate(file_bytes)

        skill = await self._repo.get_by_name(name)
        if skill is None:
            raise SkillNotFoundError(name)

        if await self._repo.version_exists(skill.id, validated.manifest.version):
            raise VersionConflictError(name, validated.manifest.version)

        s3_key, sha256, file_size = self._storage.upload_skill_package(
            name, validated.manifest.version, validated.raw_bytes
        )

        now = datetime.now(UTC)
        meta = validated.manifest.model_dump()
        if validated.readme_content:
            meta["readme"] = validated.readme_content
        version = SkillVersion(
            skill_id=skill.id,
            version=validated.manifest.version,
            changelog=changelog,
            checksum_sha256=sha256,
            s3_key=s3_key,
            file_size=file_size,
            skill_meta=meta,
            published_at=now,
        )
        await self._repo.create_version(version)

        deps = [
            SkillDependency(
                skill_version_id=version.id,
                dependency_skill_name=d.name,
                version_constraint=d.version,
                is_optional=d.optional,
            )
            for d in validated.manifest.dependencies
        ]
        if deps:
            await self._repo.create_dependencies(deps)

        await self._repo.update_skill(skill, latest_version=validated.manifest.version)
        await self._session.commit()
        logger.info(
            "version_published",
            skill=name,
            version=validated.manifest.version,
            deps=len(deps),
        )
        return PublishVersionResponse(
            skill_name=name,
            version=validated.manifest.version,
            checksum_sha256=sha256,
            s3_key=s3_key,
            file_size=file_size,
            dependencies_count=len(deps),
            published_at=now,
        )

    async def get_version(self, name: str, ver: str) -> VersionDetailResponse:
        skill = await self._repo.get_by_name(name)
        if skill is None:
            raise SkillNotFoundError(name)

        version = await self._repo.get_version(skill.id, ver)
        if version is None:
            raise SkillNotFoundError(f"{name}@{ver}")

        return VersionDetailResponse(
            version=version.version,
            changelog=version.changelog,
            checksum_sha256=version.checksum_sha256,
            s3_key=version.s3_key,
            file_size=version.file_size,
            skill_meta=version.skill_meta,
            published_at=version.published_at,
            dependencies=[
                DependencyInfo(
                    name=d.dependency_skill_name,
                    version_constraint=d.version_constraint,
                    optional=d.is_optional,
                )
                for d in version.dependencies
            ],
        )

    async def search_skills(
        self,
        params: SearchParams,
        *,
        owner_principal: Principal | None = None,
    ) -> PaginatedSkillsResponse:
        author_id: uuid.UUID | None = None
        if owner_principal is not None:
            uid = await self._user_repo.get_id_by_keycloak_sub(owner_principal.sub)
            if uid is None:
                return PaginatedSkillsResponse(
                    items=[],
                    total=0,
                    page=params.page,
                    size=params.size,
                    pages=0,
                )
            author_id = uid

        skills, total = await self._repo.search_skills(
            q=params.q,
            category=params.category,
            tags=params.tags,
            sort=params.sort,
            order=params.order,
            page=params.page,
            size=params.size,
            author_id=author_id,
        )
        pages = math.ceil(total / params.size) if total > 0 else 0
        return PaginatedSkillsResponse(
            items=[self._to_summary(s) for s in skills],
            total=total,
            page=params.page,
            size=params.size,
            pages=pages,
        )

    async def download_version(self, name: str, version: str) -> str:
        """Return a presigned download URL for a specific skill version."""
        skill = await self._repo.get_by_name(name)
        if skill is None:
            raise SkillNotFoundError(name)

        ver = await self._repo.get_version(skill.id, version)
        if ver is None:
            raise SkillNotFoundError(f"{name}@{version}")

        return self._storage.get_download_url(ver.s3_key)

    @staticmethod
    def _to_summary(skill: Skill) -> SkillSummaryResponse:
        return SkillSummaryResponse(
            name=skill.name,
            namespace=skill.namespace,
            display_name=skill.display_name,
            description=skill.description,
            category=skill.category,
            latest_version=skill.latest_version,
            download_count=skill.download_count,
            tags=[t.name for t in skill.tags],
            created_at=skill.created_at,
            updated_at=skill.updated_at,
        )

    @staticmethod
    def _to_detail(skill: Skill) -> SkillDetailResponse:
        versions = sorted(skill.versions, key=lambda v: v.published_at or v.created_at, reverse=True)
        return SkillDetailResponse(
            name=skill.name,
            namespace=skill.namespace,
            display_name=skill.display_name,
            description=skill.description,
            category=skill.category,
            latest_version=skill.latest_version,
            download_count=skill.download_count,
            tags=[t.name for t in skill.tags],
            created_at=skill.created_at,
            updated_at=skill.updated_at,
            versions=[
                VersionSummary(
                    version=v.version,
                    changelog=v.changelog,
                    checksum_sha256=v.checksum_sha256,
                    file_size=v.file_size,
                    published_at=v.published_at,
                )
                for v in versions
            ],
        )
