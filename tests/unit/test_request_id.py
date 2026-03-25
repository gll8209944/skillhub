"""Unit tests for X-Request-ID middleware."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from skillhub.main import app


@pytest.mark.anyio
async def test_request_id_generated() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    request_id = response.headers.get("X-Request-ID")
    assert request_id is not None
    assert len(request_id) > 0


@pytest.mark.anyio
async def test_request_id_echoed() -> None:
    custom_id = "my-custom-request-id-12345"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health", headers={"X-Request-ID": custom_id})

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == custom_id


@pytest.mark.anyio
async def test_request_id_is_uuid_format() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/info")

    request_id = response.headers.get("X-Request-ID")
    assert request_id is not None
    parts = request_id.split("-")
    assert len(parts) == 5
