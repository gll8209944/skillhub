"""Integration tests for Skill CRUD + Version API (IT-001 ~ IT-012).

Uses an in-memory SQLite async engine to avoid requiring PostgreSQL.
MinIO storage is mocked. Tests exercise the full HTTP → Service → Repo stack.
"""

from __future__ import annotations

import io
import json
import tarfile
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import String, event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.ext.compiler import compiles

from skillhub.auth.dependencies import get_current_user, get_current_user_optional
from skillhub.auth.models import Principal, Role
from skillhub.core.storage import StorageAdapter
from skillhub.models.base import Base


@compiles(TSVECTOR, "sqlite")
def _compile_tsvector_sqlite(type_, compiler, **kw):
    return "TEXT"


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    return "TEXT"


def _make_tarball(manifest: dict) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        data = json.dumps(manifest).encode()
        info = tarfile.TarInfo(name="skill.json")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
        sm = b"# skill\n\ncontent\n"
        si = tarfile.TarInfo(name="SKILL.md")
        si.size = len(sm)
        tar.addfile(si, io.BytesIO(sm))
    return buf.getvalue()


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


_mock_minio = MagicMock()
_upload_counter = 0


def _mock_upload(name: str, version: str, data: bytes) -> tuple[str, str, int]:
    global _upload_counter
    _upload_counter += 1
    from skillhub.pkg.infrastructure.tar_utils import compute_sha256
    s3_key = f"skills/{name}/{version}/{name}-{version}.tar.gz"
    return s3_key, compute_sha256(data), len(data)


_mock_minio.upload_skill_package = _mock_upload


def _override_storage() -> StorageAdapter:
    return _mock_minio  # type: ignore[return-value]


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    async def _fake_developer() -> Principal:
        return Principal(
            sub="it-skill-api",
            username="it-skill-api",
            roles=[Role.DEVELOPER],
        )

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    app.dependency_overrides[get_current_user] = _fake_developer
    app.dependency_overrides[get_current_user_optional] = _fake_developer
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
async def client_anon() -> AsyncIterator[AsyncClient]:
    """No JWT override — optional auth is absent."""
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_it001_create_and_get_skill(client: AsyncClient) -> None:
    """IT-001: create → get detail"""
    resp = await client.post("/api/v1/skills", json={"name": "my-skill"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "my-skill"
    assert data["latest_version"] is None

    resp2 = await client.get("/api/v1/skills/my-skill")
    assert resp2.status_code == 200
    assert resp2.json()["versions"] == []


@pytest.mark.anyio
async def test_it002_create_duplicate(client: AsyncClient) -> None:
    """IT-002: duplicate name → 409"""
    await client.post("/api/v1/skills", json={"name": "dup-skill"})
    resp = await client.post("/api/v1/skills", json={"name": "dup-skill"})
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "SKILL_ALREADY_EXISTS"


@pytest.mark.anyio
async def test_it003_publish_first_version(client: AsyncClient) -> None:
    """IT-003: publish v1 → latest_version updated"""
    await client.post("/api/v1/skills", json={"name": "versioned"})
    tarball = _make_tarball({"name": "versioned", "version": "1.0.0"})
    resp = await client.post(
        "/api/v1/skills/versioned/versions",
        files={"file": ("pkg.tar.gz", tarball, "application/gzip")},
        data={"changelog": "initial"},
    )
    assert resp.status_code == 201
    assert resp.json()["version"] == "1.0.0"

    detail = await client.get("/api/v1/skills/versioned")
    assert detail.json()["latest_version"] == "1.0.0"


@pytest.mark.anyio
async def test_it004_publish_second_version(client: AsyncClient) -> None:
    """IT-004: publish v2 → latest = v2, versions[0] = v2"""
    await client.post("/api/v1/skills", json={"name": "multi-ver"})
    t1 = _make_tarball({"name": "multi-ver", "version": "1.0.0"})
    t2 = _make_tarball({"name": "multi-ver", "version": "2.0.0"})
    await client.post(
        "/api/v1/skills/multi-ver/versions",
        files={"file": ("p.tar.gz", t1, "application/gzip")},
    )
    await client.post(
        "/api/v1/skills/multi-ver/versions",
        files={"file": ("p.tar.gz", t2, "application/gzip")},
    )
    detail = await client.get("/api/v1/skills/multi-ver")
    d = detail.json()
    assert d["latest_version"] == "2.0.0"
    assert len(d["versions"]) == 2
    assert d["versions"][0]["version"] == "2.0.0"


@pytest.mark.anyio
async def test_it005_duplicate_version(client: AsyncClient) -> None:
    """IT-005: same version twice → 409"""
    await client.post("/api/v1/skills", json={"name": "dup-ver"})
    t = _make_tarball({"name": "dup-ver", "version": "1.0.0"})
    await client.post(
        "/api/v1/skills/dup-ver/versions",
        files={"file": ("p.tar.gz", t, "application/gzip")},
    )
    resp = await client.post(
        "/api/v1/skills/dup-ver/versions",
        files={"file": ("p.tar.gz", t, "application/gzip")},
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "VERSION_CONFLICT"


@pytest.mark.anyio
async def test_it006_invalid_tarball(client: AsyncClient) -> None:
    """IT-006: random bytes → 400"""
    await client.post("/api/v1/skills", json={"name": "bad-pkg"})
    resp = await client.post(
        "/api/v1/skills/bad-pkg/versions",
        files={"file": ("p.tar.gz", b"not-a-tarball", "application/gzip")},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_PACKAGE"


@pytest.mark.anyio
async def test_it007_tarball_no_skill_json(client: AsyncClient) -> None:
    """IT-007: tar.gz without skill.json → 400"""
    await client.post("/api/v1/skills", json={"name": "no-manifest"})
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        data = b"# README"
        info = tarfile.TarInfo(name="README.md")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    resp = await client.post(
        "/api/v1/skills/no-manifest/versions",
        files={"file": ("p.tar.gz", buf.getvalue(), "application/gzip")},
    )
    assert resp.status_code == 400


@pytest.mark.anyio
async def test_it008_invalid_semver(client: AsyncClient) -> None:
    """IT-008: invalid semver → 400"""
    await client.post("/api/v1/skills", json={"name": "bad-semver"})
    t = _make_tarball({"name": "bad-semver", "version": "not.a.semver"})
    resp = await client.post(
        "/api/v1/skills/bad-semver/versions",
        files={"file": ("p.tar.gz", t, "application/gzip")},
    )
    assert resp.status_code == 400


@pytest.mark.anyio
async def test_it009_publish_to_unknown_skill(client: AsyncClient) -> None:
    """IT-009: publish to non-existent skill → 404"""
    t = _make_tarball({"name": "ghost", "version": "1.0.0"})
    resp = await client.post(
        "/api/v1/skills/ghost/versions",
        files={"file": ("p.tar.gz", t, "application/gzip")},
    )
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_it010_patch_description_and_tags(client: AsyncClient) -> None:
    """IT-010: PATCH update desc + tags"""
    await client.post(
        "/api/v1/skills", json={"name": "patch-me", "tags": ["old"]}
    )
    resp = await client.patch(
        "/api/v1/skills/patch-me",
        json={"description": "updated", "tags": ["new-tag"]},
    )
    assert resp.status_code == 200
    d = resp.json()
    assert d["description"] == "updated"
    assert "new-tag" in d["tags"]


@pytest.mark.anyio
async def test_it011_get_unknown_version(client: AsyncClient) -> None:
    """IT-011: GET non-existent version → 404"""
    await client.post("/api/v1/skills", json={"name": "no-ver"})
    resp = await client.get("/api/v1/skills/no-ver/versions/9.9.9")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_it012_publish_with_dependencies(client: AsyncClient) -> None:
    """IT-012: publish with deps → dependencies stored"""
    await client.post("/api/v1/skills", json={"name": "with-deps"})
    manifest = {
        "name": "with-deps",
        "version": "1.0.0",
        "dependencies": [
            {"name": "base-lib", "version": ">=1.0.0"},
            {"name": "optional-lib", "version": ">=0.5.0", "optional": True},
        ],
    }
    t = _make_tarball(manifest)
    resp = await client.post(
        "/api/v1/skills/with-deps/versions",
        files={"file": ("p.tar.gz", t, "application/gzip")},
    )
    assert resp.status_code == 201
    assert resp.json()["dependencies_count"] == 2

    ver_resp = await client.get("/api/v1/skills/with-deps/versions/1.0.0")
    assert ver_resp.status_code == 200
    deps = ver_resp.json()["dependencies"]
    assert len(deps) == 2
    assert deps[0]["name"] == "base-lib"
    assert deps[1]["optional"] is True


# --- SH-20: owner=me ---


@pytest.mark.anyio
async def test_sh20_owner_me_requires_auth(client_anon: AsyncClient) -> None:
    r = await client_anon.get("/api/v1/skills?owner=me")
    assert r.status_code == 401


@pytest.mark.anyio
async def test_sh20_owner_invalid_returns_400(client: AsyncClient) -> None:
    r = await client.get("/api/v1/skills?owner=alice")
    assert r.status_code == 400


@pytest.mark.anyio
async def test_sh20_owner_me_lists_only_own(client: AsyncClient) -> None:
    """Same ASGI app: switch JWT overrides in-process so two authors hit one DB."""
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    await client.post("/api/v1/skills", json={"name": "mine-only"})

    async def _fake_other() -> Principal:
        return Principal(
            sub="it-other-dev",
            username="it-other-dev",
            roles=[Role.DEVELOPER],
        )

    async def _fake_developer() -> Principal:
        return Principal(
            sub="it-skill-api",
            username="it-skill-api",
            roles=[Role.DEVELOPER],
        )

    app.dependency_overrides[get_current_user] = _fake_other
    app.dependency_overrides[get_current_user_optional] = _fake_other
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c2:
        r2 = await c2.post("/api/v1/skills", json={"name": "theirs-only"})
        assert r2.status_code == 201

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    app.dependency_overrides[get_current_user] = _fake_developer
    app.dependency_overrides[get_current_user_optional] = _fake_developer

    r = await client.get("/api/v1/skills?owner=me")
    assert r.status_code == 200
    data = r.json()
    names = {x["name"] for x in data["items"]}
    assert "mine-only" in names
    assert "theirs-only" not in names


@pytest.mark.anyio
async def test_sh20_owner_me_empty_when_no_user_row(client_anon: AsyncClient) -> None:
    """Anonymous fixture cannot call owner=me; use client with new sub and no creates."""
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    async def _ghost() -> Principal:
        return Principal(
            sub="ghost-no-skills",
            username="ghost",
            roles=[Role.DEVELOPER],
        )

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    app.dependency_overrides[get_current_user] = _ghost
    app.dependency_overrides[get_current_user_optional] = _ghost
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as c:
            r = await c.get("/api/v1/skills?owner=me")
            assert r.status_code == 200
            assert r.json()["items"] == []
            assert r.json()["total"] == 0
    finally:
        app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_sh20_owner_me_pagination(client: AsyncClient) -> None:
    for i in range(3):
        await client.post("/api/v1/skills", json={"name": f"pag-me-{i}"})
    r = await client.get("/api/v1/skills?owner=me&page=2&size=1&sort=name")
    assert r.status_code == 200
    d = r.json()
    assert d["page"] == 2
    assert d["size"] == 1
    assert len(d["items"]) == 1


@pytest.mark.anyio
async def test_sh20_owner_me_sort_downloads(client: AsyncClient) -> None:
    await client.post("/api/v1/skills", json={"name": "low-dl"})
    await client.post("/api/v1/skills", json={"name": "high-dl"})
    r = await client.get("/api/v1/skills?owner=me&sort=downloads&order=desc")
    assert r.status_code == 200
    assert r.json()["total"] >= 2
