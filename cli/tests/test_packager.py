"""TC-11-07~11: Packager tests."""

import hashlib
import json
import tarfile
import io
from pathlib import Path

from skillhub_cli.infrastructure.packager import Packager


def _create_project(tmp_path: Path) -> Path:
    proj = tmp_path / "test-skill"
    proj.mkdir()
    (proj / "skill.json").write_text(json.dumps({"name": "test-skill", "version": "1.0.0"}))
    (proj / "SKILL.md").write_text("# test-skill\n")
    (proj / "README.md").write_text("# README\n")
    return proj


def test_packages_files(tmp_path):
    """TC-11-07: normal packaging returns valid PackageBundle."""
    proj = _create_project(tmp_path)
    bundle = Packager().build(proj)
    assert bundle.file_count == 3
    assert bundle.size > 0
    assert len(bundle.sha256) == 64


def test_excludes_git_dir(tmp_path):
    """TC-11-08: .git directory is excluded from tar."""
    proj = _create_project(tmp_path)
    git_dir = proj / ".git"
    git_dir.mkdir()
    (git_dir / "HEAD").write_text("ref: refs/heads/main")

    bundle = Packager().build(proj)
    with tarfile.open(fileobj=io.BytesIO(bundle.data), mode="r:gz") as tar:
        names = tar.getnames()
    assert not any(".git" in n for n in names)


def test_excludes_pycache(tmp_path):
    """TC-11-09: __pycache__ directory is excluded."""
    proj = _create_project(tmp_path)
    cache = proj / "__pycache__"
    cache.mkdir()
    (cache / "mod.cpython-311.pyc").write_bytes(b"\x00")

    bundle = Packager().build(proj)
    with tarfile.open(fileobj=io.BytesIO(bundle.data), mode="r:gz") as tar:
        names = tar.getnames()
    assert not any("__pycache__" in n for n in names)


def test_sha256_consistency(tmp_path):
    """TC-11-10: SHA256 of data matches bundle.sha256."""
    proj = _create_project(tmp_path)
    bundle = Packager().build(proj)
    recomputed = hashlib.sha256(bundle.data).hexdigest()
    assert bundle.sha256 == recomputed


def test_minimal_project(tmp_path):
    """TC-11-11: project with only skill.json yields file_count=1."""
    proj = tmp_path / "minimal"
    proj.mkdir()
    (proj / "skill.json").write_text("{}")
    bundle = Packager().build(proj)
    assert bundle.file_count == 1
