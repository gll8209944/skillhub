"""RBAC security E2E (SH-25): HTTP stack + role fixtures, SQLite ASGI.

Exercises 401 vs 403 and no side effects on denied writes. Uses dependency
overrides for JWT principals (same integration style as test_skill_api).
"""

from __future__ import annotations

import io
import json
import logging
import tarfile
from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, func, select
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.ext.compiler import compiles

from skillhub.auth.dependencies import get_current_user, get_current_user_optional
from skillhub.auth.models import Principal, Role
from skillhub.core.storage import StorageAdapter
from skillhub.models.base import Base
from skillhub.models.download import DownloadLog
from skillhub.models.skill import Skill

logger = logging.getLogger("skillhub.rbac_e2e")


@compiles(TSVECTOR, "sqlite")
def _compile_tsvector_sqlite(type_, compiler, **kw):
    return "TEXT"


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    return "TEXT"


_engine = create_async_engine("sqlite+aiosqlite://", echo=False)
_SessionLocal = async_sessionmaker(_engine, expire_on_commit=False)


@event.listens_for(_engine.sync_engine, "connect")
def _enable_fk(dbapi_conn, _rec):
    dbapi_conn.execute("PRAGMA foreign_keys=ON")


@pytest.fixture(autouse=True)
async def _setup_db():
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def _override_session() -> AsyncIterator[AsyncSession]:
    async with _SessionLocal() as session:
        yield session


def _make_tarball(manifest: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        data = json.dumps(manifest).encode()
        info = tarfile.TarInfo(name="skill.json")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
        sm = b"# s\n\nbody\n"
        si = tarfile.TarInfo(name="SKILL.md")
        si.size = len(sm)
        tar.addfile(si, io.BytesIO(sm))
    return buf.getvalue()


_mock_minio = MagicMock()


def _mock_upload(name: str, version: str, data: bytes) -> tuple[str, str, int]:
    from skillhub.pkg.infrastructure.tar_utils import compute_sha256

    s3_key = f"skills/{name}/{version}/{name}-{version}.tar.gz"
    return s3_key, compute_sha256(data), len(data)


_mock_minio.upload_skill_package = _mock_upload
_mock_minio.get_download_url = MagicMock(return_value="https://minio.local/presigned-url")


def _override_storage() -> StorageAdapter:
    return _mock_minio  # type: ignore[return-value]


def _principal(role: Role) -> Principal:
    return Principal(
        sub=f"rbac-{role.value.lower()}",
        username=f"rbac-{role.value.lower()}",
        roles=[role],
    )


@pytest.fixture
async def app_with_db():
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    yield app
    app.dependency_overrides.clear()


def _bind_user(app, role: Role) -> None:
    p = _principal(role)

    async def _u() -> Principal:
        return p

    app.dependency_overrides[get_current_user] = _u
    app.dependency_overrides[get_current_user_optional] = _u


def _clear_auth_overrides(app) -> None:
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_current_user_optional, None)


async def _publish_version_as_developer(app_with_db, skill_name: str, version: str) -> None:
    body = _make_tarball(
        {
            "name": skill_name,
            "version": version,
            "description": "x",
            "dependencies": [],
        }
    )
    _bind_user(app_with_db, Role.DEVELOPER)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        resp = await c.post(
            f"/api/v1/skills/{skill_name}/versions",
            files={"file": ("p.tar.gz", body, "application/gzip")},
            data={"changelog": ""},
        )
    _clear_auth_overrides(app_with_db)
    assert resp.status_code == 201, resp.text


@pytest.fixture
async def client_anon(app_with_db) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
async def rbac_seed_skill(app_with_db) -> str:
    """Create a skill as DEVELOPER, then clear auth overrides (ordering-safe)."""
    name = "rbac-seed-skill"
    _bind_user(app_with_db, Role.DEVELOPER)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        resp = await c.post("/api/v1/skills", json={"name": name})
        assert resp.status_code == 201, resp.text
    app_with_db.dependency_overrides.pop(get_current_user, None)
    app_with_db.dependency_overrides.pop(get_current_user_optional, None)
    return name


@pytest.fixture
async def client_viewer(app_with_db, rbac_seed_skill: str) -> AsyncIterator[AsyncClient]:
    """Depends on rbac_seed_skill so VIEWER is bound after seed and not overwritten."""
    _bind_user(app_with_db, Role.VIEWER)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app_with_db.dependency_overrides.pop(get_current_user, None)
    app_with_db.dependency_overrides.pop(get_current_user_optional, None)


@pytest.fixture
async def client_developer(app_with_db, rbac_seed_skill: str) -> AsyncIterator[AsyncClient]:
    """Runs after rbac_seed_skill so DEVELOPER is bound after seed clears overrides."""
    _bind_user(app_with_db, Role.DEVELOPER)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app_with_db.dependency_overrides.pop(get_current_user, None)
    app_with_db.dependency_overrides.pop(get_current_user_optional, None)


@pytest.fixture
async def client_team_lead(app_with_db) -> AsyncIterator[AsyncClient]:
    _bind_user(app_with_db, Role.TEAM_LEAD)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app_with_db.dependency_overrides.pop(get_current_user, None)
    app_with_db.dependency_overrides.pop(get_current_user_optional, None)


@pytest.fixture
async def client_admin(app_with_db) -> AsyncIterator[AsyncClient]:
    _bind_user(app_with_db, Role.ADMIN)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app_with_db.dependency_overrides.pop(get_current_user, None)
    app_with_db.dependency_overrides.pop(get_current_user_optional, None)


async def _count_skills() -> int:
    async with _SessionLocal() as s:
        r = await s.execute(select(func.count()).select_from(Skill))
        return int(r.scalar_one())


async def _count_download_logs() -> int:
    async with _SessionLocal() as s:
        r = await s.execute(select(func.count()).select_from(DownloadLog))
        return int(r.scalar_one())


async def _get_skill_display_name(name: str) -> str | None:
    async with _SessionLocal() as s:
        r = await s.execute(select(Skill.display_name).where(Skill.name == name))
        row = r.one_or_none()
        return str(row[0]) if row else None


@pytest.mark.anyio
async def test_tc25_01_anon_create_skill_401_no_row(
    client_anon: AsyncClient,
) -> None:
    before = await _count_skills()
    resp = await client_anon.post("/api/v1/skills", json={"name": "anon-skill"})
    logger.info("TC-25-01 POST /skills -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 401
    assert await _count_skills() == before


@pytest.mark.anyio
async def test_tc25_02_viewer_create_skill_403_no_row(client_viewer: AsyncClient) -> None:
    before = await _count_skills()
    resp = await client_viewer.post("/api/v1/skills", json={"name": "viewer-skill"})
    logger.info("TC-25-02 POST /skills -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 403
    assert "DEVELOPER" in resp.json().get("detail", "")
    assert await _count_skills() == before


@pytest.mark.anyio
async def test_tc25_03_viewer_patch_skill_403_no_change(
    client_viewer: AsyncClient,
    rbac_seed_skill: str,
) -> None:
    before_name = await _get_skill_display_name(rbac_seed_skill)
    resp = await client_viewer.patch(
        f"/api/v1/skills/{rbac_seed_skill}",
        json={"display_name": "Hacked Title"},
    )
    logger.info("TC-25-03 PATCH /skills/{name} -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 403
    assert await _get_skill_display_name(rbac_seed_skill) == before_name


@pytest.mark.anyio
async def test_tc25_04_viewer_publish_version_403(
    client_viewer: AsyncClient,
    rbac_seed_skill: str,
) -> None:
    body = _make_tarball(
        {
            "name": rbac_seed_skill,
            "version": "1.0.0",
            "description": "x",
            "dependencies": [],
        }
    )
    resp = await client_viewer.post(
        f"/api/v1/skills/{rbac_seed_skill}/versions",
        files={"file": ("p.tar.gz", body, "application/gzip")},
        data={"changelog": ""},
    )
    logger.info("TC-25-04 POST /versions -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 403


@pytest.mark.anyio
async def test_tc25_05_anon_download_log_401_no_log(
    client_anon: AsyncClient,
    rbac_seed_skill: str,
) -> None:
    before = await _count_download_logs()
    resp = await client_anon.post(
        "/api/v1/download-logs",
        json={"skill_name": rbac_seed_skill, "version": "1.0.0"},
    )
    logger.info("TC-25-05 POST /download-logs -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 401
    assert await _count_download_logs() == before


@pytest.mark.anyio
async def test_tc25_06_viewer_download_log_403_no_log(
    client_viewer: AsyncClient,
    rbac_seed_skill: str,
) -> None:
    before = await _count_download_logs()
    resp = await client_viewer.post(
        "/api/v1/download-logs",
        json={"skill_name": rbac_seed_skill, "version": "1.0.0"},
    )
    logger.info("TC-25-06 POST /download-logs -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 403
    assert await _count_download_logs() == before


@pytest.mark.anyio
async def test_tc25_07_forbidden_responses_include_role_hint(client_viewer: AsyncClient) -> None:
    resp = await client_viewer.post("/api/v1/skills", json={"name": "x"})
    assert resp.status_code == 403
    detail = resp.json().get("detail", "")
    assert "Role" in detail or "DEVELOPER" in detail


@pytest.mark.anyio
async def test_tc25_08_team_lead_cannot_create_skill_403(client_team_lead: AsyncClient) -> None:
    before = await _count_skills()
    resp = await client_team_lead.post("/api/v1/skills", json={"name": "tl-skill"})
    logger.info("TC-25-08 TEAM_LEAD POST /skills -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 403
    assert await _count_skills() == before


@pytest.mark.anyio
async def test_tc25_09_admin_can_create_skill_201(client_admin: AsyncClient) -> None:
    name = "rbac-admin-skill"
    resp = await client_admin.post("/api/v1/skills", json={"name": name})
    logger.info("TC-25-09 ADMIN POST /skills -> %s %s", resp.status_code, resp.text[:300])
    assert resp.status_code == 201
    assert resp.json()["name"] == name


@pytest.mark.anyio
async def test_tc25_10_developer_can_record_download_201(
    client_developer: AsyncClient,
    rbac_seed_skill: str,
) -> None:
    """Publish a version so record_download finds the skill row."""
    body = _make_tarball(
        {
            "name": rbac_seed_skill,
            "version": "0.1.0",
            "description": "x",
            "dependencies": [],
        }
    )
    pub = await client_developer.post(
        f"/api/v1/skills/{rbac_seed_skill}/versions",
        files={"file": ("p.tar.gz", body, "application/gzip")},
        data={"changelog": ""},
    )
    assert pub.status_code == 201, pub.text
    before = await _count_download_logs()
    resp = await client_developer.post(
        "/api/v1/download-logs",
        json={"skill_name": rbac_seed_skill, "version": "0.1.0"},
    )
    logger.info("TC-25-10 DEVELOPER POST /download-logs -> %s", resp.status_code)
    assert resp.status_code == 201
    data = resp.json()
    assert data["skill_name"] == rbac_seed_skill
    assert data["version"] == "0.1.0"
    assert await _count_download_logs() == before + 1


@pytest.mark.anyio
async def test_tc25_11_viewer_stats_trends_200(client_viewer: AsyncClient) -> None:
    """Trends require auth only (not DEVELOPER); VIEWER may read."""
    resp = await client_viewer.get("/api/v1/stats/trends?days=7")
    logger.info("TC-25-11 VIEWER GET /stats/trends -> %s", resp.status_code)
    assert resp.status_code == 200
    data = resp.json()
    assert "trends" in data and "days" in data


# --- SH-21 download_logs HTTP API (extends RBAC matrix DB) ---


@pytest.mark.anyio
async def test_tc21_03_missing_skill_name_422(client_developer: AsyncClient) -> None:
    resp = await client_developer.post("/api/v1/download-logs", json={"version": "1.0.0"})
    assert resp.status_code == 422


@pytest.mark.anyio
async def test_tc21_04_unknown_skill_404_no_log(client_developer: AsyncClient) -> None:
    before = await _count_download_logs()
    resp = await client_developer.post(
        "/api/v1/download-logs",
        json={"skill_name": "no-such-skill-sh21", "version": "1.0.0"},
    )
    assert resp.status_code == 404
    assert await _count_download_logs() == before


@pytest.mark.anyio
async def test_tc21_05_trends_sum_increases_after_download_log(
    client_developer: AsyncClient,
    rbac_seed_skill: str,
) -> None:
    body = _make_tarball(
        {
            "name": rbac_seed_skill,
            "version": "9.9.9",
            "description": "x",
            "dependencies": [],
        }
    )
    pub = await client_developer.post(
        f"/api/v1/skills/{rbac_seed_skill}/versions",
        files={"file": ("p.tar.gz", body, "application/gzip")},
        data={"changelog": ""},
    )
    assert pub.status_code == 201, pub.text
    t1 = await client_developer.get("/api/v1/stats/trends?days=7")
    assert t1.status_code == 200
    before_sum = sum(int(p["downloads"]) for p in t1.json()["trends"])
    resp = await client_developer.post(
        "/api/v1/download-logs",
        json={"skill_name": rbac_seed_skill, "version": "9.9.9"},
    )
    assert resp.status_code == 201, resp.text
    t2 = await client_developer.get("/api/v1/stats/trends?days=7")
    assert t2.status_code == 200
    after_sum = sum(int(p["downloads"]) for p in t2.json()["trends"])
    assert after_sum == before_sum + 1


@pytest.mark.anyio
async def test_tc25_12_anon_package_download_401(
    app_with_db,
    client_anon: AsyncClient,
    rbac_seed_skill: str,
) -> None:
    await _publish_version_as_developer(app_with_db, rbac_seed_skill, "1.0.0")
    before = await _count_download_logs()
    resp = await client_anon.get(
        f"/api/v1/skills/{rbac_seed_skill}/versions/1.0.0/download",
    )
    assert resp.status_code == 401
    assert await _count_download_logs() == before


@pytest.mark.anyio
async def test_tc25_13_viewer_package_download_403(
    app_with_db,
    rbac_seed_skill: str,
) -> None:
    await _publish_version_as_developer(app_with_db, rbac_seed_skill, "2.0.0")
    before = await _count_download_logs()
    _bind_user(app_with_db, Role.VIEWER)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        resp = await c.get(
            f"/api/v1/skills/{rbac_seed_skill}/versions/2.0.0/download",
        )
    _clear_auth_overrides(app_with_db)
    assert resp.status_code == 403
    assert await _count_download_logs() == before


@pytest.mark.anyio
async def test_tc25_14_team_lead_package_download_200_records_log(
    app_with_db,
    rbac_seed_skill: str,
) -> None:
    await _publish_version_as_developer(app_with_db, rbac_seed_skill, "3.0.0")
    before = await _count_download_logs()
    _bind_user(app_with_db, Role.TEAM_LEAD)
    transport = ASGITransport(app=app_with_db)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        resp = await c.get(
            f"/api/v1/skills/{rbac_seed_skill}/versions/3.0.0/download",
        )
    _clear_auth_overrides(app_with_db)
    assert resp.status_code == 200
    data = resp.json()
    assert "download_url" in data
    assert await _count_download_logs() == before + 1
