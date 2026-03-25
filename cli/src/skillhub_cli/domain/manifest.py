"""Skill manifest domain models and validation — pure functions, no IO."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

SLUG_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(-[\w.]+)?(\+[\w.]+)?$")


@dataclass(frozen=True)
class SkillManifest:
    name: str
    version: str
    description: str
    author: str
    agent_types: list[str] = field(default_factory=lambda: ["cursor"])
    dependencies: dict[str, str] = field(default_factory=dict)
    keywords: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    errors: list[str]
    warnings: list[str]


@dataclass(frozen=True)
class PackageBundle:
    data: bytes
    sha256: str
    size: int
    file_count: int


def validate_manifest(m: SkillManifest) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    if not SLUG_RE.match(m.name):
        errors.append(f"name '{m.name}' must be a lowercase slug (a-z0-9 and hyphens)")
    if not SEMVER_RE.match(m.version):
        errors.append(f"version '{m.version}' must be valid semver (e.g. 1.0.0)")
    if not m.description:
        errors.append("description is required")
    if not m.author:
        errors.append("author is required")
    for dep in m.dependencies:
        if isinstance(dep, dict):
            dep_name = dep.get("name", "")
        else:
            dep_name = dep
        if not isinstance(dep_name, str) or not SLUG_RE.match(dep_name):
            errors.append(f"dependency name '{dep_name}' must be a lowercase slug")
    return ValidationResult(valid=len(errors) == 0, errors=errors, warnings=warnings)
