"""Unit tests for SkillRepository (UT-REPO-001 ~ UT-REPO-006).

These tests mock the AsyncSession to verify repository method logic
without requiring a real database.
"""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from skillhub.models.dependency import SkillDependency
from skillhub.models.skill import Skill, SkillVersion
from skillhub.models.tag import Tag
from skillhub.repositories.skill_repo import SkillRepository


def _make_repo() -> tuple[SkillRepository, AsyncMock]:
    session = AsyncMock()
    return SkillRepository(session), session


@pytest.mark.anyio
async def test_create_skill_adds_to_session() -> None:
    """UT-REPO-001"""
    repo, session = _make_repo()
    skill = Skill(name="test", namespace="default")
    await repo.create_skill(skill)
    session.add.assert_called_once_with(skill)
    session.flush.assert_called_once()


@pytest.mark.anyio
async def test_get_by_name_returns_skill() -> None:
    """UT-REPO-002"""
    repo, session = _make_repo()
    mock_result = MagicMock()
    expected_skill = Skill(name="found")
    mock_result.scalar_one_or_none.return_value = expected_skill
    session.execute.return_value = mock_result

    result = await repo.get_by_name("found")
    assert result is expected_skill
    session.execute.assert_called_once()


@pytest.mark.anyio
async def test_version_exists_true() -> None:
    """UT-REPO-003"""
    repo, session = _make_repo()
    mock_result = MagicMock()
    mock_result.scalar.return_value = True
    session.execute.return_value = mock_result

    assert await repo.version_exists(uuid.uuid4(), "1.0.0") is True


@pytest.mark.anyio
async def test_version_exists_false() -> None:
    """UT-REPO-004"""
    repo, session = _make_repo()
    mock_result = MagicMock()
    mock_result.scalar.return_value = False
    session.execute.return_value = mock_result

    assert await repo.version_exists(uuid.uuid4(), "9.9.9") is False


@pytest.mark.anyio
async def test_create_dependencies_batch() -> None:
    """UT-REPO-005"""
    repo, session = _make_repo()
    deps = [
        SkillDependency(
            skill_version_id=uuid.uuid4(),
            dependency_skill_name="dep-a",
            version_constraint=">=1.0.0",
        ),
        SkillDependency(
            skill_version_id=uuid.uuid4(),
            dependency_skill_name="dep-b",
            version_constraint=">=2.0.0",
        ),
    ]
    await repo.create_dependencies(deps)
    session.add_all.assert_called_once_with(deps)
    session.flush.assert_called_once()


@pytest.mark.anyio
async def test_get_or_create_tags_idempotent() -> None:
    """UT-REPO-006"""
    repo, session = _make_repo()
    existing_tag = Tag(name="existing")

    call_count = 0

    async def mock_execute(stmt):
        nonlocal call_count
        call_count += 1
        result = MagicMock()
        if call_count == 1:
            result.scalar_one_or_none.return_value = existing_tag
        else:
            result.scalar_one_or_none.return_value = None
        return result

    session.execute = mock_execute

    tags = await repo.get_or_create_tags(["existing", "new-one"])
    assert len(tags) == 2
    assert tags[0] is existing_tag
    assert tags[1].name == "new-one"
