"""Tests for the skillhub.pkg sub-package."""

import tempfile
from pathlib import Path

from skillhub.pkg.domain.schema import SkillManifest
from skillhub.pkg.infrastructure.tar_utils import compute_sha256, pack_skill, unpack_skill


def test_skill_manifest_minimal() -> None:
    manifest = SkillManifest(name="test-skill", version="1.0.0")
    assert manifest.name == "test-skill"
    assert manifest.version == "1.0.0"
    assert manifest.entry_point == "SKILL.md"
    assert manifest.dependencies == []


def test_skill_manifest_with_deps() -> None:
    manifest = SkillManifest(
        name="my/skill",
        version="2.1.0",
        description="A test skill",
        dependencies=[{"name": "base/util", "version": ">=1.0.0"}],
    )
    assert len(manifest.dependencies) == 1
    assert manifest.dependencies[0].name == "base/util"


def test_compute_sha256() -> None:
    digest = compute_sha256(b"hello world")
    assert len(digest) == 64
    assert digest == "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"


def test_pack_unpack_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as src:
        src_path = Path(src)
        (src_path / "SKILL.md").write_text("# Test Skill")
        (src_path / "skill.json").write_text('{"name": "test", "version": "1.0.0"}')

        archive, sha = pack_skill(src_path)
        assert len(archive) > 0
        assert len(sha) == 64

    with tempfile.TemporaryDirectory() as dest:
        dest_path = Path(dest)
        unpack_skill(archive, dest_path)
        assert (dest_path / "SKILL.md").exists()
        assert (dest_path / "skill.json").exists()
