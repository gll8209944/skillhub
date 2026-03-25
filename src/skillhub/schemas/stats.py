"""Request/response schemas for stats API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RecordDownloadRequest(BaseModel):
    """Body for POST /api/v1/download-logs (SH-21 / SH-25 RBAC E2E)."""

    skill_name: str = Field(..., min_length=1, max_length=256)
    version: str = Field(..., min_length=1, max_length=64)


class RecordDownloadResponse(BaseModel):
    """Successful POST /api/v1/download-logs (SH-21: 201 Created)."""

    skill_name: str
    version: str
