"""Unit tests for InfoClient."""

from unittest.mock import MagicMock

import httpx
import pytest

from skillhub_cli.core.errors import PackageNotFoundError
from skillhub_cli.infrastructure.info_client import InfoClient


def _mock_response(status_code: int, json_data=None) -> MagicMock:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=resp
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


class TestInfoClient:
    def test_get_skill_ok(self):
        http = MagicMock(spec=httpx.Client)
        data = {"name": "my-skill", "latest_version": "1.0.0", "author": "me"}
        http.get.return_value = _mock_response(200, data)
        client = InfoClient(http)
        result = client.get_skill("my-skill")
        assert result["name"] == "my-skill"

    def test_get_skill_404(self):
        http = MagicMock(spec=httpx.Client)
        http.get.return_value = _mock_response(404)
        client = InfoClient(http)
        with pytest.raises(PackageNotFoundError):
            client.get_skill("nonexist")

    def test_get_versions_ok(self):
        http = MagicMock(spec=httpx.Client)
        detail = {
            "name": "my-skill",
            "latest_version": "2.0.0",
            "versions": [
                {"version": "1.0.0", "changelog": "init", "published_at": "2026-01-01T00:00:00"},
                {"version": "2.0.0", "changelog": "next", "published_at": None},
            ],
        }
        http.get.return_value = _mock_response(200, detail)
        client = InfoClient(http)
        result = client.get_versions("my-skill")
        assert len(result) == 2
        assert result[0]["version"] == "1.0.0"
        http.get.assert_called_once()
