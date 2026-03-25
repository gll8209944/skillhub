"""Pydantic DTOs for marketplace registry endpoint."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MarketplaceSkill(BaseModel):
    name: str
    namespace: str
    display_name: str
    description: str
    category: str
    latest_version: str | None
    download_count: int
    tags: list[str]


class MarketplaceResponse(BaseModel):
    schema_version: str = Field(default="1.0")
    skills: list[MarketplaceSkill]
    generated_at: datetime
