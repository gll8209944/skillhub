"""Integration tests for search/list and download endpoints (SH-06).

Uses an in-memory SQLite async engine. MinIO storage is mocked.
"""

from __future__ import annotations

import io
import json
import tarfile
from collections.abc import AsyncIterator
from unittest.mock import MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.ext.compiler import compiles

from skillhub.auth.dependencies import get_current_user, get_current_user_optional
from skillhub.auth.models import Principal, Role
from skillhub.core.cache import CacheAdapter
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
        sm = b"# s\n\nbody\n"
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


def _mock_upload(name: str, version: str, data: bytes) -> tuple[str, str, int]:
    from skillhub.pkg.infrastructure.tar_utils import compute_sha256
    s3_key = f"skills/{name}/{version}/{name}-{version}.tar.gz"
    return s3_key, compute_sha256(data), len(data)


_mock_minio.upload_skill_package = _mock_upload
_mock_minio.get_download_url = MagicMock(return_value="https://minio.local/presigned-url")


def _override_storage() -> StorageAdapter:
    return _mock_minio  # type: ignore[return-value]


def _override_cache() -> CacheAdapter | None:
    return None


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    from skillhub.api.deps import get_cache, get_session, get_storage
    from skillhub.main import app

    async def _fake_developer() -> Principal:
        return Principal(
            sub="it-search-api",
            username="it-search-api",
            roles=[Role.DEVELOPER],
        )

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    app.dependency_overrides[get_cache] = _override_cache
    app.dependency_overrides[get_current_user] = _fake_developer
    app.dependency_overrides[get_current_user_optional] = _fake_developer
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


async def _create_skill(client: AsyncClient, name: str, **kwargs) -> dict:
    payload = {"name": name, **kwargs}
    resp = await client.post("/api/v1/skills", json=payload)
    assert resp.status_code == 201
    return resp.json()


async def _publish_version(client: AsyncClient, name: str, version: str) -> dict:
    tarball = _make_tarball({"name": name, "version": version})
    resp = await client.post(
        f"/api/v1/skills/{name}/versions",
        files={"file": ("pkg.tar.gz", tarball, "application/gzip")},
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.mark.anyio
async def test_list_skills_empty(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/skills")
    assert resp.status_code == 200
    data = resp.json()
    assert data["items"] == []
    assert data["total"] == 0
    assert data["page"] == 1
    assert data["pages"] == 0


@pytest.mark.anyio
async def test_list_skills_returns_created(client: AsyncClient) -> None:
    await _create_skill(client, "alpha")
    await _create_skill(client, "beta")

    resp = await client.get("/api/v1/skills")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.anyio
async def test_list_skills_pagination(client: AsyncClient) -> None:
    for i in range(5):
        await _create_skill(client, f"skill-{i:02d}")

    resp = await client.get("/api/v1/skills", params={"page": 1, "size": 2})
    data = resp.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["pages"] == 3

    resp2 = await client.get("/api/v1/skills", params={"page": 3, "size": 2})
    data2 = resp2.json()
    assert len(data2["items"]) == 1


@pytest.mark.anyio
async def test_search_by_query(client: AsyncClient) -> None:
    await _create_skill(client, "robot-nav", description="Navigation for robots")
    await _create_skill(client, "robot-arm", description="Arm control module")
    await _create_skill(client, "data-pipeline", description="ETL pipeline tool")

    resp = await client.get("/api/v1/skills", params={"q": "robot"})
    data = resp.json()
    assert data["total"] == 2
    names = {item["name"] for item in data["items"]}
    assert names == {"robot-nav", "robot-arm"}


@pytest.mark.anyio
async def test_search_by_tags(client: AsyncClient) -> None:
    await _create_skill(client, "tagged-a", tags=["navigation", "ros"])
    await _create_skill(client, "tagged-b", tags=["vision"])
    await _create_skill(client, "tagged-c", tags=["navigation"])

    resp = await client.get("/api/v1/skills", params={"tags": "navigation"})
    data = resp.json()
    assert data["total"] == 2
    names = {item["name"] for item in data["items"]}
    assert names == {"tagged-a", "tagged-c"}


@pytest.mark.anyio
async def test_sort_by_name_asc(client: AsyncClient) -> None:
    await _create_skill(client, "charlie")
    await _create_skill(client, "alpha")
    await _create_skill(client, "bravo")

    resp = await client.get("/api/v1/skills", params={"sort": "name", "order": "asc"})
    data = resp.json()
    names = [item["name"] for item in data["items"]]
    assert names == ["alpha", "bravo", "charlie"]


@pytest.mark.anyio
async def test_download_version_returns_url(client: AsyncClient) -> None:
    await _create_skill(client, "dl-test")
    await _publish_version(client, "dl-test", "1.0.0")

    resp = await client.get("/api/v1/skills/dl-test/versions/1.0.0/download")
    assert resp.status_code == 200
    data = resp.json()
    assert "download_url" in data
    assert data["download_url"] == "https://minio.local/presigned-url"


@pytest.mark.anyio
async def test_download_version_anonymous_401(client: AsyncClient) -> None:
    from skillhub.main import app

    await _create_skill(client, "anon-dl")
    await _publish_version(client, "anon-dl", "1.0.0")
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_current_user_optional, None)
    resp = await client.get("/api/v1/skills/anon-dl/versions/1.0.0/download")
    assert resp.status_code == 401


@pytest.mark.anyio
async def test_download_version_not_found(client: AsyncClient) -> None:
    await _create_skill(client, "no-ver-dl")
    resp = await client.get("/api/v1/skills/no-ver-dl/versions/9.9.9/download")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_download_skill_not_found(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/skills/ghost/versions/1.0.0/download")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_search_combined_query_and_tags(client: AsyncClient) -> None:
    await _create_skill(client, "nav-ros", description="ROS navigation", tags=["ros"])
    await _create_skill(client, "nav-plain", description="Plain navigation", tags=["basic"])
    await _create_skill(client, "arm-ros", description="ROS arm control", tags=["ros"])

    resp = await client.get("/api/v1/skills", params={"q": "nav", "tags": "ros"})
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "nav-ros"
