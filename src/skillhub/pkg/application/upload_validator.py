"""Upload validation pipeline for skill tar.gz packages."""

from __future__ import annotations

import io
import json
import tarfile
from dataclasses import dataclass

import semver
from pydantic import ValidationError

from skillhub.core.exceptions import InvalidPackageError
from skillhub.pkg.domain.schema import SkillManifest
from skillhub.pkg.infrastructure.tar_utils import compute_sha256


@dataclass
class ValidatedPackage:
    manifest: SkillManifest
    raw_bytes: bytes
    sha256: str
    readme_content: str = ""


class UploadValidator:
    def validate(self, file_bytes: bytes) -> ValidatedPackage:
        self._check_tarball(file_bytes)
        manifest_json = self._extract_skill_json(file_bytes)
        manifest = self._parse_manifest(manifest_json)
        self._check_semver(manifest.version)
        sha256 = compute_sha256(file_bytes)
        readme = self._extract_readme(file_bytes, manifest.entry_point)
        if not readme.strip():
            raise InvalidPackageError(
                f"Entry point {manifest.entry_point!r} is missing or empty in the package. "
                "Pack the real SKILL.md body at package root (or match entry_point), then publish again."
            )
        return ValidatedPackage(
            manifest=manifest, raw_bytes=file_bytes, sha256=sha256, readme_content=readme,
        )

    @staticmethod
    def _check_tarball(data: bytes) -> None:
        try:
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz"):
                pass
        except (tarfile.TarError, EOFError, OSError) as exc:
            raise InvalidPackageError("Invalid tar.gz archive") from exc

    @staticmethod
    def _extract_skill_json(data: bytes) -> str:
        try:
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
                for member in tar.getmembers():
                    basename = member.name.rsplit("/", 1)[-1]
                    if basename == "skill.json" and member.isfile():
                        f = tar.extractfile(member)
                        if f is not None:
                            return f.read().decode("utf-8")
        except (tarfile.TarError, EOFError) as exc:
            raise InvalidPackageError("Invalid tar.gz archive") from exc
        raise InvalidPackageError("skill.json not found in archive")

    @staticmethod
    def _parse_manifest(raw_json: str) -> SkillManifest:
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise InvalidPackageError(f"skill.json is not valid JSON: {exc}") from exc
        try:
            return SkillManifest(**data)
        except ValidationError as exc:
            raise InvalidPackageError(f"skill.json validation failed: {exc}") from exc

    @staticmethod
    def _extract_readme(data: bytes, entry_point: str) -> str:
        """Extract entry_point (typically SKILL.md) from archive.

        Matches basename case-insensitively. If multiple members share that basename
        (e.g. empty root SKILL.md + nested copy), prefer the longest non-empty UTF-8 body.
        """
        ep_norm = entry_point.strip().replace("\\", "/")
        ep_base = ep_norm.rsplit("/", 1)[-1].lower()
        candidates: list[tuple[str, str]] = []
        try:
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
                for member in tar.getmembers():
                    if not member.isfile():
                        continue
                    name = member.name.replace("\\", "/").lstrip("./")
                    base = name.rsplit("/", 1)[-1].lower()
                    if base != ep_base:
                        continue
                    f = tar.extractfile(member)
                    if f is None:
                        continue
                    try:
                        text = f.read().decode("utf-8")
                    except UnicodeDecodeError:
                        continue
                    candidates.append((name, text))
        except (tarfile.TarError, EOFError):
            return ""
        if not candidates:
            return ""
        exact = [
            c
            for c in candidates
            if c[0] == ep_norm or c[0].endswith("/" + ep_norm) or c[0] == ep_base
        ]
        pool = exact if exact else candidates
        nonempty = [c for c in pool if c[1].strip()]
        if nonempty:
            return max(nonempty, key=lambda x: len(x[1]))[1]
        return pool[0][1]

    @staticmethod
    def _check_semver(version: str) -> None:
        try:
            semver.Version.parse(version)
        except ValueError as exc:
            raise InvalidPackageError(f"Invalid semver: {version}") from exc
