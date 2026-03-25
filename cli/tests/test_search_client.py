"""Unit tests for SearchClient."""

from unittest.mock import MagicMock

import httpx
import pytest

from skillhub_cli.core.errors import SkillHubCLIError
from skillhub_cli.infrastructure.search_client import SearchClient


def _mock_response(status_code: int, json_data: dict) -> MagicMock:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=resp
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


class TestSearchClient:
    def test_search_ok(self):
        http = MagicMock(spec=httpx.Client)
        payload = {"items": [{"name": "a", "latest_version": "1.0.0", "download_count": 3}], "total": 1}
        http.get.return_value = _mock_response(200, payload)

        client = SearchClient(http)
        result = client.search("test")
        assert result["total"] == 1
        assert result["items"][0]["name"] == "a"
        http.get.assert_called_once_with(
            "/api/v1/skills",
            params={"q": "test", "page": 1, "size": 20, "sort": "name"},
        )

    def test_search_with_tags(self):
        http = MagicMock(spec=httpx.Client)
        http.get.return_value = _mock_response(200, {"items": [], "total": 0})

        client = SearchClient(http)
        client.search("q", tags=["ai", "ml"])
        _, kwargs = http.get.call_args
        assert "ai,ml" in kwargs["params"]["tags"]
        assert kwargs["params"]["size"] == 20

    def test_search_server_error(self):
        http = MagicMock(spec=httpx.Client)
        http.get.return_value = _mock_response(500, {})

        client = SearchClient(http)
        with pytest.raises(SkillHubCLIError, match="Search failed"):
            client.search("q")
