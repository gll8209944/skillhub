"""Aggregated health check endpoint — probes PG, Redis, MinIO, Keycloak."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import redis.asyncio as aioredis
import structlog
from fastapi import APIRouter
from minio import Minio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from skillhub.config import settings

logger = structlog.get_logger()
router = APIRouter()

_pg_engine: AsyncEngine | None = None


def _get_pg_engine() -> AsyncEngine:
    global _pg_engine  # noqa: PLW0603
    if _pg_engine is None:
        _pg_engine = create_async_engine(
            settings.database_url, pool_size=1, max_overflow=0, pool_pre_ping=True
        )
    return _pg_engine


async def _check_postgres() -> dict[str, Any]:
    try:
        engine = _get_pg_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "healthy"}
    except Exception as exc:
        logger.warning("health_postgres_fail", error=str(exc))
        return {"status": "unhealthy", "error": str(exc)}


async def _check_redis() -> dict[str, Any]:
    try:
        client = aioredis.from_url(settings.redis_url, decode_responses=True)
        pong = await client.ping()
        await client.aclose()
        return {"status": "healthy" if pong else "unhealthy"}
    except Exception as exc:
        logger.warning("health_redis_fail", error=str(exc))
        return {"status": "unhealthy", "error": str(exc)}


def _minio_bucket_check() -> dict[str, Any]:
    """Synchronous MinIO probe — called via asyncio.to_thread."""
    client = Minio(
        endpoint=settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )
    exists = client.bucket_exists(settings.minio_bucket)
    return {"status": "healthy", "bucket_exists": exists}


async def _check_minio() -> dict[str, Any]:
    try:
        return await asyncio.to_thread(_minio_bucket_check)
    except Exception as exc:
        logger.warning("health_minio_fail", error=str(exc))
        return {"status": "unhealthy", "error": str(exc)}


async def _check_keycloak() -> dict[str, Any]:
    url = f"{settings.keycloak_url}/health/ready"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url)
        if resp.status_code == 200:
            return {"status": "healthy"}
        return {"status": "unhealthy", "http_status": resp.status_code}
    except Exception as exc:
        logger.warning("health_keycloak_fail", error=str(exc))
        return {"status": "unhealthy", "error": str(exc)}


@router.get("/health")
async def aggregated_health() -> dict[str, Any]:
    """Aggregated health check probing all infrastructure dependencies."""
    pg, rd, mc, kc = await asyncio.gather(
        _check_postgres(),
        _check_redis(),
        _check_minio(),
        _check_keycloak(),
        return_exceptions=True,
    )

    def _safe(result: Any) -> dict[str, Any]:
        if isinstance(result, Exception):
            return {"status": "unhealthy", "error": str(result)}
        return result

    checks = {
        "self": {"status": "healthy", "service": "skillhub-api"},
        "postgres": _safe(pg),
        "redis": _safe(rd),
        "minio": _safe(mc),
        "keycloak": _safe(kc),
    }

    all_healthy = all(c.get("status") == "healthy" for c in checks.values())
    return {
        "status": "healthy" if all_healthy else "degraded",
        "checks": checks,
    }
