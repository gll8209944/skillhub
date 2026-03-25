"""TC-11-12~16: PublishClient tests."""

import httpx
import pytest

from skillhub_cli.core.errors import VersionConflictError
from skillhub_cli.domain.manifest import SkillManifest
from skillhub_cli.infrastructure.publish_client import PublishClient


def _manifest() -> SkillManifest:
    return SkillManifest(
        name="test-skill",
        version="1.0.0",
        description="test",
        author="alice",
    )


def _mock_transport(status: int, json_body: dict | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=json_body or {})
    return httpx.MockTransport(handler)


def test_upload_version_201():
    """TC-11-12: upload_version 201 returns response dict."""
    transport = _mock_transport(201, {"id": "abc"})
    client = PublishClient(httpx.Client(transport=transport, base_url="http://test"))
    result = client.upload_version("test-skill", "1.0.0", b"data", "sha256abc")
    assert result == {"id": "abc"}


def test_upload_version_409():
    """TC-11-13: upload_version 409 raises VersionConflictError."""
    transport = _mock_transport(409)
    client = PublishClient(httpx.Client(transport=transport, base_url="http://test"))
    with pytest.raises(VersionConflictError):
        client.upload_version("test-skill", "1.0.0", b"data", "sha")


def test_upload_version_401():
    """TC-11-14: upload_version 401 raises HTTPStatusError."""
    transport = _mock_transport(401)
    client = PublishClient(httpx.Client(transport=transport, base_url="http://test"))
    with pytest.raises(httpx.HTTPStatusError):
        client.upload_version("test-skill", "1.0.0", b"data", "sha")


def test_create_skill_201():
    """TC-11-15: create_skill 201 returns response dict."""
    transport = _mock_transport(201, {"name": "test-skill"})
    client = PublishClient(httpx.Client(transport=transport, base_url="http://test"))
    result = client.create_skill(_manifest())
    assert result == {"name": "test-skill"}


def test_create_skill_409():
    """TC-11-16: create_skill 409 returns exists marker."""
    transport = _mock_transport(409)
    client = PublishClient(httpx.Client(transport=transport, base_url="http://test"))
    result = client.create_skill(_manifest())
    assert result == {"exists": True}
