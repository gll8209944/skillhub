"""TC-11-01~06: SkillManifest validation tests."""

from skillhub_cli.domain.manifest import SkillManifest, validate_manifest


def _valid_manifest(**overrides) -> SkillManifest:
    defaults = dict(
        name="my-skill",
        version="1.0.0",
        description="A test skill",
        author="alice",
    )
    defaults.update(overrides)
    return SkillManifest(**defaults)


def test_valid_manifest():
    """TC-11-01: fully valid manifest passes."""
    r = validate_manifest(_valid_manifest())
    assert r.valid is True
    assert r.errors == []


def test_name_uppercase_rejected():
    """TC-11-02: name with uppercase fails slug check."""
    r = validate_manifest(_valid_manifest(name="MySkill"))
    assert r.valid is False
    assert any("slug" in e for e in r.errors)


def test_version_non_semver():
    """TC-11-03: non-semver version is rejected."""
    r = validate_manifest(_valid_manifest(version="abc"))
    assert r.valid is False
    assert any("semver" in e for e in r.errors)


def test_description_empty():
    """TC-11-04: empty description is rejected."""
    r = validate_manifest(_valid_manifest(description=""))
    assert r.valid is False
    assert any("description" in e for e in r.errors)


def test_author_empty():
    """TC-11-05: empty author is rejected."""
    r = validate_manifest(_valid_manifest(author=""))
    assert r.valid is False
    assert any("author" in e for e in r.errors)


def test_dependency_name_non_slug():
    """TC-11-06: dependency name with uppercase fails slug check."""
    r = validate_manifest(_valid_manifest(dependencies={"BadName": "^1.0.0"}))
    assert r.valid is False
    assert any("BadName" in e and "slug" in e for e in r.errors)
