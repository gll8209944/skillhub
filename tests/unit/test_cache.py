"""Unit tests for CacheAdapter with mocked Redis."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from skillhub.core.cache import CacheAdapter


@pytest.fixture
def adapter() -> CacheAdapter:
    return CacheAdapter("redis://localhost:6379/0")


@pytest.mark.anyio
async def test_get_returns_cached_value(adapter: CacheAdapter) -> None:
    mock_redis = AsyncMock()
    mock_redis.get = AsyncMock(return_value='{"items": []}')
    adapter._redis = mock_redis

    result = await adapter.get("search:abc")
    assert result == '{"items": []}'
    mock_redis.get.assert_awaited_once_with("search:abc")


@pytest.mark.anyio
async def test_get_returns_none_on_miss(adapter: CacheAdapter) -> None:
    mock_redis = AsyncMock()
    mock_redis.get = AsyncMock(return_value=None)
    adapter._redis = mock_redis

    result = await adapter.get("search:miss")
    assert result is None


@pytest.mark.anyio
async def test_set_stores_with_ttl(adapter: CacheAdapter) -> None:
    mock_redis = AsyncMock()
    mock_redis.set = AsyncMock()
    adapter._redis = mock_redis

    await adapter.set("key1", "val1", ttl=60)
    mock_redis.set.assert_awaited_once_with("key1", "val1", ex=60)


@pytest.mark.anyio
async def test_delete_pattern_removes_matching_keys(adapter: CacheAdapter) -> None:
    mock_redis = AsyncMock()

    async def _scan_iter(match=None):
        for k in ["search:a", "search:b"]:
            yield k

    mock_redis.scan_iter = _scan_iter
    mock_redis.delete = AsyncMock()
    adapter._redis = mock_redis

    await adapter.delete_pattern("search:*")
    mock_redis.delete.assert_awaited_once_with("search:a", "search:b")


@pytest.mark.anyio
async def test_graceful_degradation_on_get_error(adapter: CacheAdapter) -> None:
    mock_redis = AsyncMock()
    mock_redis.get = AsyncMock(side_effect=ConnectionError("refused"))
    adapter._redis = mock_redis

    result = await adapter.get("key")
    assert result is None


@pytest.mark.anyio
async def test_graceful_degradation_on_set_error(adapter: CacheAdapter) -> None:
    mock_redis = AsyncMock()
    mock_redis.set = AsyncMock(side_effect=ConnectionError("refused"))
    adapter._redis = mock_redis

    await adapter.set("key", "val")


@pytest.mark.anyio
async def test_graceful_degradation_when_no_client(adapter: CacheAdapter) -> None:
    with patch("skillhub.core.cache.CacheAdapter._get_client", new_callable=AsyncMock, return_value=None):
        result = await adapter.get("key")
    assert result is None


def test_make_key_deterministic() -> None:
    k1 = CacheAdapter.make_key("search", q="hello", page=1)
    k2 = CacheAdapter.make_key("search", q="hello", page=1)
    assert k1 == k2
    assert k1.startswith("search:")


def test_make_key_varies_with_params() -> None:
    k1 = CacheAdapter.make_key("search", q="hello")
    k2 = CacheAdapter.make_key("search", q="world")
    assert k1 != k2
