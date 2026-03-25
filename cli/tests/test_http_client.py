"""TC-10-25 ~ TC-10-26: httpx client factory tests."""

from __future__ import annotations

from unittest.mock import MagicMock

from skillhub_cli.core.errors import NotLoggedInError
from skillhub_cli.domain.config import CliConfig
from skillhub_cli.infrastructure.http_client import create_api_client


class TestCreateApiClient:
    def test_authenticated_client(self) -> None:  # TC-10-25
        ensure = MagicMock()
        ensure.execute.return_value = "test-access-token"
        client = create_api_client(CliConfig(), ensure_auth=ensure)
        assert "Authorization" in client.headers
        assert client.headers["Authorization"] == "Bearer test-access-token"
        assert "X-Request-ID" in client.headers
        client.close()

    def test_anonymous_client(self) -> None:  # TC-10-26
        ensure = MagicMock()
        ensure.execute.side_effect = NotLoggedInError()
        client = create_api_client(CliConfig(), ensure_auth=ensure)
        assert "Authorization" not in client.headers
        assert "X-Request-ID" in client.headers
        client.close()

    def test_no_ensure_auth(self) -> None:
        client = create_api_client(CliConfig())
        assert "Authorization" not in client.headers
        assert "X-Request-ID" in client.headers
        client.close()
