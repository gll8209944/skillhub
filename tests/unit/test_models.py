"""ORM model import and basic field tests."""

from skillhub.models import (
    Base,
    DownloadLog,
    Skill,
    SkillDependency,
    SkillVersion,
    Tag,
    User,
    skill_tags,
)


def test_all_models_registered() -> None:
    table_names = set(Base.metadata.tables.keys())
    expected = {"skills", "skill_versions", "skill_dependencies", "users", "tags", "skill_tags", "download_logs"}
    assert expected.issubset(table_names), f"Missing tables: {expected - table_names}"


def test_skill_tablename() -> None:
    assert Skill.__tablename__ == "skills"


def test_skill_version_tablename() -> None:
    assert SkillVersion.__tablename__ == "skill_versions"


def test_user_tablename() -> None:
    assert User.__tablename__ == "users"


def test_tag_tablename() -> None:
    assert Tag.__tablename__ == "tags"


def test_download_log_tablename() -> None:
    assert DownloadLog.__tablename__ == "download_logs"


def test_skill_dependency_tablename() -> None:
    assert SkillDependency.__tablename__ == "skill_dependencies"


def test_skill_tags_association_table() -> None:
    assert skill_tags.name == "skill_tags"
    col_names = {c.name for c in skill_tags.columns}
    assert col_names == {"skill_id", "tag_id"}
