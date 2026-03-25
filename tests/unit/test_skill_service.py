"""Unit tests for SkillService (UT-SVC-001 ~ UT-SVC-010)."""

from __future__ import annotations

import io
import json
import tarfile
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from skillhub.auth.models import Principal, Role
from skillhub.core.exceptions import (
    SkillAlreadyExistsError,
    SkillNotFoundError,
    VersionConflictError,
)
from skillhub.schemas.skill import CreateSkillRequest, UpdateSkillRequest
from skillhub.services.skill_service import SkillService

_UT_PRINCIPAL = Principal(sub="ut-user", username="ut-user", roles=[Role.DEVELOPER])


def _make_tarball(manifest: dict) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        data = json.dumps(manifest).encode()
        info = tarfile.TarInfo(name="skill.json")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
        sm = b"# test-skill\n\ncontent\n"
        si = tarfile.TarInfo(name="SKILL.md")
        si.size = len(sm)
        tar.addfile(si, io.BytesIO(sm))
    return buf.getvalue()


def _fake_skill(name: str = "test-skill", **kwargs) -> SimpleNamespace:
    now = datetime.now(UTC)
    defaults = dict(
        id=uuid.uuid4(),
        name=name,
        namespace="default",
        display_name="Test Skill",
        description="desc",
        category="general",
        status="draft",
        latest_version=None,
        download_count=0,
        created_at=now,
        updated_at=now,
        tags=[],
        versions=[],
    )
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def _make_service() -> tuple[SkillService, AsyncMock, MagicMock]:
    session = AsyncMock()
    storage = MagicMock()
    svc = SkillService(session=session, storage=storage)
    return svc, session, storage


@pytest.mark.anyio
async def test_create_skill_success() -> None:
    """UT-SVC-001"""
    svc, session, _ = _make_service()
    skill = _fake_skill()
    now = datetime.now(UTC)
    _defaults = {"created_at": now, "updated_at": now, "category": "general", "download_count": 0}

    async def _mock_refresh(obj, **kw):
        for attr, val in _defaults.items():
            if getattr(obj, attr, None) is None:
                object.__setattr__(obj, attr, val)

    owner = SimpleNamespace(id=uuid.uuid4())
    with patch.object(svc._repo, "get_by_name", return_value=None), \
         patch.object(svc._repo, "get_or_create_tags", return_value=[]), \
         patch.object(svc._repo, "create_skill", return_value=skill), \
         patch.object(svc._user_repo, "ensure_from_principal", new_callable=AsyncMock, return_value=owner):
        session.refresh = _mock_refresh
        result = await svc.create_skill(CreateSkillRequest(name="test-skill"), _UT_PRINCIPAL)
        assert result.name == "test-skill"


@pytest.mark.anyio
async def test_create_skill_duplicate() -> None:
    """UT-SVC-002"""
    svc, _, _ = _make_service()
    with patch.object(svc._repo, "get_by_name", return_value=_fake_skill()):
        with pytest.raises(SkillAlreadyExistsError):
            await svc.create_skill(CreateSkillRequest(name="test-skill"), _UT_PRINCIPAL)


@pytest.mark.anyio
async def test_get_skill_success() -> None:
    """UT-SVC-003"""
    svc, _, _ = _make_service()
    skill = _fake_skill(versions=[], tags=[])
    with patch.object(svc._repo, "get_by_name", return_value=skill):
        result = await svc.get_skill("test-skill")
        assert result.name == "test-skill"
        assert result.versions == []


@pytest.mark.anyio
async def test_get_skill_not_found() -> None:
    """UT-SVC-004"""
    svc, _, _ = _make_service()
    with patch.object(svc._repo, "get_by_name", return_value=None):
        with pytest.raises(SkillNotFoundError):
            await svc.get_skill("nope")


@pytest.mark.anyio
async def test_update_skill_description() -> None:
    """UT-SVC-005"""
    svc, session, _ = _make_service()
    skill = _fake_skill()
    session.refresh = AsyncMock()
    with patch.object(svc._repo, "get_by_name", return_value=skill), \
         patch.object(svc._repo, "update_skill", return_value=skill):
        result = await svc.update_skill(
            "test-skill", UpdateSkillRequest(description="new desc")
        )
        assert result.name == "test-skill"


@pytest.mark.anyio
async def test_update_skill_tags() -> None:
    """UT-SVC-006"""
    svc, session, _ = _make_service()
    tag = SimpleNamespace(name="newtag")
    skill = _fake_skill()
    session.refresh = AsyncMock()
    with patch.object(svc._repo, "get_by_name", return_value=skill), \
         patch.object(svc._repo, "get_or_create_tags", return_value=[tag]), \
         patch.object(svc._repo, "update_skill", return_value=skill):
        result = await svc.update_skill(
            "test-skill", UpdateSkillRequest(tags=["newtag"])
        )
        assert result.name == "test-skill"


@pytest.mark.anyio
async def test_publish_version_success() -> None:
    """UT-SVC-007"""
    svc, session, storage = _make_service()
    skill = _fake_skill()
    tarball = _make_tarball({"name": "test-skill", "version": "1.0.0"})

    storage.upload_skill_package.return_value = ("s3/key", "a" * 64, len(tarball))

    version_ns = SimpleNamespace(id=uuid.uuid4())

    with patch.object(svc._repo, "get_by_name", return_value=skill), \
         patch.object(svc._repo, "version_exists", return_value=False), \
         patch.object(svc._repo, "create_version", return_value=version_ns), \
         patch.object(svc._repo, "create_dependencies"), \
         patch.object(svc._repo, "update_skill"):
        result = await svc.publish_version("test-skill", tarball)
        assert result.version == "1.0.0"
        assert result.skill_name == "test-skill"


@pytest.mark.anyio
async def test_publish_version_duplicate() -> None:
    """UT-SVC-008"""
    svc, _, _ = _make_service()
    skill = _fake_skill()
    tarball = _make_tarball({"name": "test-skill", "version": "1.0.0"})
    with patch.object(svc._repo, "get_by_name", return_value=skill), \
         patch.object(svc._repo, "version_exists", return_value=True):
        with pytest.raises(VersionConflictError):
            await svc.publish_version("test-skill", tarball)


@pytest.mark.anyio
async def test_publish_version_skill_not_found() -> None:
    """UT-SVC-009"""
    svc, _, _ = _make_service()
    tarball = _make_tarball({"name": "nope", "version": "1.0.0"})
    with patch.object(svc._repo, "get_by_name", return_value=None):
        with pytest.raises(SkillNotFoundError):
            await svc.publish_version("nope", tarball)


@pytest.mark.anyio
async def test_publish_version_db_failure_rollback() -> None:
    """UT-SVC-010: DB write fail → exception propagates"""
    svc, session, storage = _make_service()
    skill = _fake_skill()
    tarball = _make_tarball({"name": "test-skill", "version": "1.0.0"})
    storage.upload_skill_package.return_value = ("s3/key", "a" * 64, 100)

    with patch.object(svc._repo, "get_by_name", return_value=skill), \
         patch.object(svc._repo, "version_exists", return_value=False), \
         patch.object(svc._repo, "create_version", side_effect=Exception("DB fail")):
        with pytest.raises(Exception, match="DB fail"):
            await svc.publish_version("test-skill", tarball)
