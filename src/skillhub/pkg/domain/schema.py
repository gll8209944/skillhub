"""Skill package manifest (skill.json) schema definition.

Defines the Pydantic models that validate a skill.json manifest file,
which every published Skill package must include.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class SkillDependency(BaseModel):
    """A single dependency entry in skill.json."""

    name: str = Field(..., description="Dependency skill name (namespace/name)")
    version: str = Field(..., description="Semver version constraint, e.g. '>=1.0.0,<2.0.0'")
    optional: bool = Field(default=False)


class SkillAuthor(BaseModel):
    """Author metadata."""

    name: str
    email: str | None = None


class SkillManifest(BaseModel):
    """Root schema for skill.json — the package manifest.

    Every published Skill tar.gz must contain a skill.json that conforms
    to this schema.  The registry validates against this on upload.
    """

    name: str = Field(..., min_length=1, max_length=128, pattern=r"^[a-z0-9_-]+(/[a-z0-9_-]+)?$")
    version: str = Field(..., description="Semver version string, e.g. '1.2.3'")
    description: str = Field(default="", max_length=2000)
    authors: list[SkillAuthor] = Field(default_factory=list)
    license: str = Field(default="MIT")
    keywords: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(
        default_factory=lambda: ["cursor", "claude-code"],
        description="Supported platforms",
    )
    dependencies: list[SkillDependency] = Field(default_factory=list)
    entry_point: str = Field(default="SKILL.md", description="Main skill file relative path")
    min_python: str | None = Field(default=None, description="Minimum Python version if applicable")
