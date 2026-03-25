"""FastAPI dependency injection — async DB session, storage adapter, and cache."""

from __future__ import annotations

from collections.abc import AsyncIterator

from minio import Minio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from skillhub.config import settings
from skillhub.core.cache import CacheAdapter
from skillhub.core.storage import StorageAdapter

_engine = create_async_engine(
    settings.database_url, pool_size=5, max_overflow=10
)
SessionLocal = async_sessionmaker(_engine, expire_on_commit=False)

_storage: StorageAdapter | None = None
_cache: CacheAdapter | None = None


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


def get_storage() -> StorageAdapter:
    global _storage  # noqa: PLW0603
    if _storage is None:
        client = Minio(
            settings.minio_endpoint,
            settings.minio_access_key,
            settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        public_client = None
        if settings.minio_public_endpoint:
            from urllib.parse import urlsplit
            pub = urlsplit(settings.minio_public_endpoint)
            public_client = Minio(
                pub.netloc,
                settings.minio_access_key,
                settings.minio_secret_key,
                secure=(pub.scheme == "https"),
            )
        _storage = StorageAdapter(client, settings.minio_bucket, public_client=public_client)
    return _storage


def get_cache() -> CacheAdapter | None:
    global _cache  # noqa: PLW0603
    if _cache is None:
        _cache = CacheAdapter(settings.redis_url)
    return _cache
