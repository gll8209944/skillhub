"""Unit tests for UploadValidator (UT-VAL-001 ~ UT-VAL-007)."""

import io
import json
import tarfile

import pytest

from skillhub.core.exceptions import InvalidPackageError
from skillhub.pkg.application.upload_validator import UploadValidator


def _make_tarball(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, content in files.items():
            data = content.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _tar_with_skill(manifest_json: str, skill_body: str = "# Test skill\n\nBody.\n") -> bytes:
    return _make_tarball({"skill.json": manifest_json, "SKILL.md": skill_body})


def _valid_manifest(**overrides: object) -> str:
    base = {"name": "test-skill", "version": "1.0.0"}
    base.update(overrides)
    return json.dumps(base)


@pytest.fixture
def validator() -> UploadValidator:
    return UploadValidator()


def test_valid_package(validator: UploadValidator) -> None:
    """UT-VAL-001: valid tar.gz + skill.json → ValidatedPackage"""
    tarball = _tar_with_skill(_valid_manifest())
    result = validator.validate(tarball)
    assert result.manifest.name == "test-skill"
    assert result.manifest.version == "1.0.0"
    assert len(result.sha256) == 64
    assert "Test skill" in result.readme_content


def test_invalid_tarball(validator: UploadValidator) -> None:
    """UT-VAL-002: non tar.gz → InvalidPackageError"""
    with pytest.raises(InvalidPackageError, match="Invalid tar.gz"):
        validator.validate(b"not a tarball at all")


def test_tarball_without_skill_json(validator: UploadValidator) -> None:
    """UT-VAL-003: tar.gz without skill.json → InvalidPackageError"""
    tarball = _make_tarball({"README.md": "# Hello"})
    with pytest.raises(InvalidPackageError, match="skill.json not found"):
        validator.validate(tarball)


def test_missing_name_field(validator: UploadValidator) -> None:
    """UT-VAL-004: skill.json missing name → InvalidPackageError"""
    tarball = _make_tarball({"skill.json": json.dumps({"version": "1.0.0"})})
    with pytest.raises(InvalidPackageError, match="validation failed"):
        validator.validate(tarball)


def test_invalid_semver(validator: UploadValidator) -> None:
    """UT-VAL-005: invalid semver → InvalidPackageError"""
    tarball = _make_tarball({"skill.json": _valid_manifest(version="abc")})
    with pytest.raises(InvalidPackageError, match="Invalid semver"):
        validator.validate(tarball)


def test_semver_with_prerelease(validator: UploadValidator) -> None:
    """UT-VAL-006: semver with pre-release → accepted"""
    tarball = _tar_with_skill(_valid_manifest(version="1.0.0-beta.1"))
    result = validator.validate(tarball)
    assert result.manifest.version == "1.0.0-beta.1"


def test_sha256_correct(validator: UploadValidator) -> None:
    """UT-VAL-007: SHA256 matches known value"""
    tarball = _tar_with_skill(_valid_manifest())
    result = validator.validate(tarball)
    from skillhub.pkg.infrastructure.tar_utils import compute_sha256
    assert result.sha256 == compute_sha256(tarball)


def test_empty_entry_point_rejected(validator: UploadValidator) -> None:
    tarball = _make_tarball(
        {"skill.json": _valid_manifest(), "SKILL.md": "   \n  \n  "},
    )
    with pytest.raises(InvalidPackageError, match="missing or empty"):
        validator.validate(tarball)


def test_prefers_longest_skill_md_when_duplicates(validator: UploadValidator) -> None:
    tarball = _make_tarball(
        {
            "skill.json": _valid_manifest(),
            "SKILL.md": "",
            "nested/SKILL.md": "# Full\n\n" + "x" * 100,
        },
    )
    result = validator.validate(tarball)
    assert len(result.readme_content) > 50
