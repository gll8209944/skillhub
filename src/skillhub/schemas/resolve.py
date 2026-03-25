"""Pydantic DTOs for dependency resolution endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ResolveRequest(BaseModel):
    skill: str = Field(..., min_length=1, max_length=128)
    version: str = Field(..., min_length=1, max_length=32)


class ResolvedItem(BaseModel):
    name: str
    version: str
    optional: bool = False


class ResolveResponse(BaseModel):
    install_order: list[ResolvedItem]
    total: int


class DependencyTreeResponse(BaseModel):
    tree: dict


class ReverseDepsResponse(BaseModel):
    skill: str
    dependents: list[str]
