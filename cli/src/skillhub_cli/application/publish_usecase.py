"""Use case: validate, package, and publish a Skill."""

from __future__ import annotations

import json
from pathlib import Path

from skillhub_cli.application.ports import PublishPort
from skillhub_cli.core.errors import ManifestNotFoundError, ManifestValidationError
from skillhub_cli.domain.manifest import (
    PackageBundle,
    SkillManifest,
    ValidationResult,
    validate_manifest,
)
from skillhub_cli.infrastructure.packager import Packager


class PublishUseCase:
    def __init__(self, packager: Packager, publisher: PublishPort) -> None:
        self._packager = packager
        self._publisher = publisher

    def validate(self, project_dir: Path) -> tuple[SkillManifest, ValidationResult]:
        manifest = self._load_manifest(project_dir)
        result = validate_manifest(manifest)
        if not result.valid:
            raise ManifestValidationError(result.errors)
        return manifest, result

    def package(self, project_dir: Path) -> PackageBundle:
        return self._packager.build(project_dir)

    def publish(self, manifest: SkillManifest, bundle: PackageBundle) -> dict:
        self._publisher.create_skill(manifest)
        return self._publisher.upload_version(
            manifest.name, manifest.version, bundle.data, bundle.sha256
        )

    @staticmethod
    def _load_manifest(project_dir: Path) -> SkillManifest:
        manifest_path = project_dir / "skill.json"
        if not manifest_path.exists():
            raise ManifestNotFoundError()
        raw = json.loads(manifest_path.read_text())
        return SkillManifest(
            name=raw.get("name", ""),
            version=raw.get("version", ""),
            description=raw.get("description", ""),
            author=raw.get("author", ""),
            agent_types=raw.get("agent_types", ["cursor"]),
            dependencies=raw.get("dependencies", {}),
            keywords=raw.get("keywords", []),
        )
