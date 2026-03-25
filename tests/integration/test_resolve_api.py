"""Integration tests for resolve/marketplace/stats API endpoints (SH-09).

Uses an in-memory SQLite async engine; same pattern as test_skill_api.py.
"""

from __future__ import annotations

import io
import json
import tarfile
from collections.abc import AsyncIterator
from datetime import UTC, datetime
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

from skillhub.auth.dependencies import get_current_user
from skillhub.auth.models import Principal, Role
from skillhub.core.storage import StorageAdapter
from skillhub.models.base import Base
from skillhub.models.download import DownloadLog
from skillhub.models.skill import Skill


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


def _override_storage() -> StorageAdapter:
    return _mock_minio  # type: ignore[return-value]


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
async def client_dev() -> AsyncIterator[AsyncClient]:
    """Authenticated DEVELOPER — required for POST /skills and publish."""
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    async def _fake_developer() -> Principal:
        return Principal(
            sub="integration-dev",
            username="integration-dev",
            roles=[Role.DEVELOPER],
        )

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    app.dependency_overrides[get_current_user] = _fake_developer
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
async def client_authed() -> AsyncIterator[AsyncClient]:
    from skillhub.api.deps import get_session, get_storage
    from skillhub.main import app

    async def _fake_user() -> Principal:
        # DEVELOPER: seed skills/versions; authenticated for /stats/trends
        return Principal(sub="trend-tester", username="trend-tester", roles=[Role.DEVELOPER])

    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_storage] = _override_storage
    app.dependency_overrides[get_current_user] = _fake_user
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


async def _seed_skill_with_version(
    client: AsyncClient,
    name: str,
    version: str,
    deps: list[dict] | None = None,
) -> None:
    """Helper: create skill + publish a version."""
    await client.post("/api/v1/skills", json={"name": name})
    manifest: dict = {"name": name, "version": version}
    if deps:
        manifest["dependencies"] = deps
    tarball = _make_tarball(manifest)
    resp = await client.post(
        f"/api/v1/skills/{name}/versions",
        files={"file": ("pkg.tar.gz", tarball, "application/gzip")},
    )
    assert resp.status_code == 201, f"Failed to seed {name}@{version}: {resp.text}"


@pytest.mark.anyio
async def test_resolve_simple_chain(client_dev: AsyncClient) -> None:
    """Resolve a skill with one dependency."""
    await _seed_skill_with_version(client_dev, "base-lib", "1.0.0")
    await _seed_skill_with_version(
        client_dev,
        "my-app",
        "1.0.0",
        deps=[{"name": "base-lib", "version": ">=1.0.0"}],
    )

    resp = await client_dev.post(
        "/api/v1/resolve",
        json={"skill": "my-app", "version": "1.0.0"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 2
    names = [i["name"] for i in data["install_order"]]
    assert "base-lib" in names
    assert "my-app" in names
    assert names.index("base-lib") < names.index("my-app")


@pytest.mark.anyio
async def test_resolve_missing_skill(client: AsyncClient) -> None:
    """Resolve a non-existent skill → 404."""
    resp = await client.post(
        "/api/v1/resolve",
        json={"skill": "ghost", "version": "1.0.0"},
    )
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "MISSING_DEPENDENCY"


@pytest.mark.anyio
async def test_deps_endpoint(client_dev: AsyncClient) -> None:
    """GET /skills/{name}/deps returns a tree."""
    await _seed_skill_with_version(client_dev, "leaf", "1.0.0")
    await _seed_skill_with_version(
        client_dev,
        "root",
        "1.0.0",
        deps=[{"name": "leaf", "version": ">=1.0.0"}],
    )

    resp = await client_dev.get("/api/v1/skills/root/deps?version=1.0.0")
    assert resp.status_code == 200
    tree = resp.json()["tree"]
    assert tree["name"] == "root"
    assert len(tree["dependencies"]) == 1
    assert tree["dependencies"][0]["name"] == "leaf"


@pytest.mark.anyio
async def test_rdeps_endpoint(client_dev: AsyncClient) -> None:
    """GET /skills/{name}/rdeps returns reverse dependents."""
    await _seed_skill_with_version(client_dev, "shared-lib", "1.0.0")
    await _seed_skill_with_version(
        client_dev,
        "consumer-a",
        "1.0.0",
        deps=[{"name": "shared-lib", "version": ">=1.0.0"}],
    )

    resp = await client_dev.get("/api/v1/skills/shared-lib/rdeps")
    assert resp.status_code == 200
    data = resp.json()
    assert data["skill"] == "shared-lib"
    assert "consumer-a" in data["dependents"]


@pytest.mark.anyio
async def test_marketplace_empty(client: AsyncClient) -> None:
    """Marketplace with no published skills returns empty list."""
    resp = await client.get("/api/v1/marketplace.json")
    assert resp.status_code == 200
    data = resp.json()
    assert data["schema_version"] == "1.0"
    assert data["skills"] == []


@pytest.mark.anyio
async def test_stats_top_empty(client: AsyncClient) -> None:
    """Stats top with no downloads returns empty items."""
    resp = await client.get("/api/v1/stats/top?limit=5")
    assert resp.status_code == 200
    data = resp.json()
    assert data["items"] == []
    assert data["limit"] == 5


@pytest.mark.anyio
async def test_stats_trends_requires_auth(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/stats/trends")
    assert resp.status_code == 401


@pytest.mark.anyio
async def test_stats_trends_days_invalid(client_authed: AsyncClient) -> None:
    resp = await client_authed.get("/api/v1/stats/trends?days=0")
    assert resp.status_code == 422


@pytest.mark.anyio
async def test_stats_trends_default_and_shape(client_authed: AsyncClient) -> None:
    resp = await client_authed.get("/api/v1/stats/trends")
    assert resp.status_code == 200
    data = resp.json()
    assert data["days"] == 30
    assert len(data["trends"]) == 30
    assert all("date" in p and "downloads" in p for p in data["trends"])


@pytest.mark.anyio
async def test_stats_trends_counts_downloads(client_authed: AsyncClient) -> None:
    await _seed_skill_with_version(client_authed, "trend-skill", "1.0.0")
    from sqlalchemy import select

    async with _SessionLocal() as session:
        r = await session.execute(select(Skill).where(Skill.name == "trend-skill"))
        skill = r.scalar_one()
        today = datetime.now(UTC).date()
        noon = datetime.combine(today, datetime.min.time(), tzinfo=UTC).replace(hour=12)
        session.add_all(
            [
                DownloadLog(
                    skill_id=skill.id,
                    version="1.0.0",
                    agent_type="cli",
                    ip_hash="h1",
                    downloaded_at=noon,
                ),
                DownloadLog(
                    skill_id=skill.id,
                    version="1.0.0",
                    agent_type="cli",
                    ip_hash="h2",
                    downloaded_at=noon,
                ),
            ]
        )
        await session.commit()

    resp = await client_authed.get("/api/v1/stats/trends?days=7")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["trends"]) == 7
    today_str = datetime.now(UTC).date().isoformat()
    point = next(p for p in data["trends"] if p["date"] == today_str)
    assert point["downloads"] == 2
