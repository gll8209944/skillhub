"""Health check and API info endpoint tests."""

import pytest
from httpx import ASGITransport, AsyncClient

from skillhub.main import app


@pytest.mark.anyio
async def test_aggregated_health_returns_200() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "checks" in data
    assert "self" in data["checks"]
    assert data["checks"]["self"]["status"] == "healthy"


@pytest.mark.anyio
async def test_api_info() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/info")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "SkillHub"


@pytest.mark.anyio
async def test_public_cli_config_uses_request_base() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="https://skillhub.example") as client:
        response = await client.get("/api/v1/public/cli-config")
    assert response.status_code == 200
    data = response.json()
    assert data["registry_url"] == "https://skillhub.example"
    assert "keycloak_url" in data
    assert data["keycloak_url"].startswith("http")
