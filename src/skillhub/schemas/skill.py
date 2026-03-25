"""Pydantic DTOs for Skill CRUD operations."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class CreateSkillRequest(BaseModel):
    name: str = Field(
        ..., min_length=1, max_length=128, pattern=r"^[a-z0-9_-]+(/[a-z0-9_-]+)?$"
    )
    namespace: str = Field(default="default", max_length=128)
    display_name: str = Field(default="", max_length=256)
    description: str = Field(default="", max_length=2000)
    category: str = Field(default="general", max_length=64)
    tags: list[str] = Field(default_factory=list)


class UpdateSkillRequest(BaseModel):
    display_name: str | None = None
    description: str | None = None
    category: str | None = None
    tags: list[str] | None = None


class VersionSummary(BaseModel):
    version: str
    changelog: str
    checksum_sha256: str
    file_size: int
    published_at: datetime | None

    model_config = {"from_attributes": True}


class SkillSummaryResponse(BaseModel):
    name: str
    namespace: str
    display_name: str
    description: str
    category: str
    latest_version: str | None
    download_count: int
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class SkillDetailResponse(SkillSummaryResponse):
    versions: list[VersionSummary]


class SearchParams(BaseModel):
    q: str | None = None
    category: str | None = None
    tags: list[str] | None = None
    sort: str = "downloads"  # downloads|updated|name|relevance
    order: str = "desc"
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)


class PaginatedSkillsResponse(BaseModel):
    items: list[SkillSummaryResponse]
    total: int
    page: int
    size: int
    pages: int
