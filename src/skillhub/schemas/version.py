"""Pydantic DTOs for version publish and detail."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DependencyInfo(BaseModel):
    name: str
    version_constraint: str
    optional: bool

    model_config = {"from_attributes": True}


class PublishVersionResponse(BaseModel):
    skill_name: str
    version: str
    checksum_sha256: str
    s3_key: str
    file_size: int
    dependencies_count: int
    published_at: datetime


class VersionDetailResponse(BaseModel):
    version: str
    changelog: str
    checksum_sha256: str
    s3_key: str
    file_size: int
    skill_meta: dict | None
    published_at: datetime | None
    dependencies: list[DependencyInfo]
