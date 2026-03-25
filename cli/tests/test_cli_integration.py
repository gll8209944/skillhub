"""TC-10-IT-01 ~ TC-10-IT-08: CLI integration tests."""

from __future__ import annotations

import time
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from skillhub_cli.application.ports import DeviceAuthResponse
from skillhub_cli.core.errors import AuthenticationError
from skillhub_cli.domain.token import TokenPair
from skillhub_cli.main import cli

from .conftest import _make_jwt


def _setup_ctx(runner_result_obj: dict | None = None) -> dict:
    """Return a preconfigured ctx.obj dict."""
    return {
        "config": MagicMock(),
        "token_store": MagicMock(),
        "auth_port": MagicMock(),
    }


class TestCLIBasic:
    def test_version(self) -> None:  # TC-10-IT-01
        result = CliRunner().invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_help(self) -> None:  # TC-10-IT-02
        result = CliRunner().invoke(cli, ["--help"])
        assert result.exit_code == 0
        for cmd in ("login", "logout", "whoami", "health"):
            assert cmd in result.output


class TestLoginCommand:
    @patch("skillhub_cli.main.ConfigManager")
    @patch("skillhub_cli.main.TokenStore")
    @patch("skillhub_cli.main.KeycloakDeviceAuth")
    @patch("skillhub_cli.main.httpx.Client")
    def test_login_success(self, mock_hc: MagicMock, mock_kc: MagicMock, mock_ts: MagicMock, mock_cm: MagicMock) -> None:  # TC-10-IT-03
        from skillhub_cli.domain.config import CliConfig

        mock_cm.return_value.load.return_value = CliConfig()
        dar = DeviceAuthResponse("dc", "ABCD", "https://kc/device", None, 600, 5)
        now = time.time()
        tok = TokenPair(_make_jwt({"sub": "u1", "preferred_username": "alice", "email": "a@b.com", "realm_access": {"roles": ["user"]}}), "rt", now + 300, now + 1800)
        mock_kc.return_value.initiate_device_auth.return_value = dar
        mock_kc.return_value.poll_token.return_value = tok

        result = CliRunner().invoke(cli, ["login"])
        assert result.exit_code == 0
        assert "Logged in" in result.output

    @patch("skillhub_cli.main.ConfigManager")
    @patch("skillhub_cli.main.TokenStore")
    @patch("skillhub_cli.main.KeycloakDeviceAuth")
    @patch("skillhub_cli.main.httpx.Client")
    def test_login_auth_error(self, mock_hc: MagicMock, mock_kc: MagicMock, mock_ts: MagicMock, mock_cm: MagicMock) -> None:  # TC-10-IT-07
        from skillhub_cli.domain.config import CliConfig

        mock_cm.return_value.load.return_value = CliConfig()
        dar = DeviceAuthResponse("dc", "ABCD", "https://kc/device", None, 600, 5)
        mock_kc.return_value.initiate_device_auth.return_value = dar
        mock_kc.return_value.poll_token.side_effect = AuthenticationError("timeout")

        result = CliRunner().invoke(cli, ["login"])
        assert result.exit_code == 1
        assert "Authentication failed" in result.output


class TestLogoutCommand:
    @patch("skillhub_cli.main.ConfigManager")
    @patch("skillhub_cli.main.TokenStore")
    @patch("skillhub_cli.main.KeycloakDeviceAuth")
    @patch("skillhub_cli.main.httpx.Client")
    def test_logout(self, mock_hc: MagicMock, mock_kc: MagicMock, mock_ts: MagicMock, mock_cm: MagicMock) -> None:  # TC-10-IT-04
        from skillhub_cli.domain.config import CliConfig

        mock_cm.return_value.load.return_value = CliConfig()
        result = CliRunner().invoke(cli, ["logout"])
        assert result.exit_code == 0
        assert "Logged out" in result.output


class TestWhoAmICommand:
    @patch("skillhub_cli.main.ConfigManager")
    @patch("skillhub_cli.main.TokenStore")
    @patch("skillhub_cli.main.KeycloakDeviceAuth")
    @patch("skillhub_cli.main.httpx.Client")
    def test_whoami_logged_in(self, mock_hc: MagicMock, mock_kc: MagicMock, mock_ts: MagicMock, mock_cm: MagicMock) -> None:  # TC-10-IT-05
        from skillhub_cli.domain.config import CliConfig

        mock_cm.return_value.load.return_value = CliConfig()
        now = time.time()
        tok = TokenPair(
            _make_jwt({"sub": "u1", "preferred_username": "bob", "email": "b@c.com", "realm_access": {"roles": ["admin"]}}),
            "rt", now + 300, now + 1800,
        )
        mock_ts.return_value.load.return_value = tok

        result = CliRunner().invoke(cli, ["whoami"])
        assert result.exit_code == 0
        assert "bob" in result.output

    @patch("skillhub_cli.main.ConfigManager")
    @patch("skillhub_cli.main.TokenStore")
    @patch("skillhub_cli.main.KeycloakDeviceAuth")
    @patch("skillhub_cli.main.httpx.Client")
    def test_whoami_not_logged_in(self, mock_hc: MagicMock, mock_kc: MagicMock, mock_ts: MagicMock, mock_cm: MagicMock) -> None:  # TC-10-IT-06
        from skillhub_cli.domain.config import CliConfig

        mock_cm.return_value.load.return_value = CliConfig()
        mock_ts.return_value.load.return_value = None

        result = CliRunner().invoke(cli, ["whoami"])
        assert result.exit_code == 1
        assert "Not logged in" in result.output


class TestTokenAutoRefresh:
    @patch("skillhub_cli.main.ConfigManager")
    @patch("skillhub_cli.main.TokenStore")
    @patch("skillhub_cli.main.KeycloakDeviceAuth")
    @patch("skillhub_cli.main.httpx.Client")
    def test_auto_refresh(self, mock_hc: MagicMock, mock_kc: MagicMock, mock_ts: MagicMock, mock_cm: MagicMock) -> None:  # TC-10-IT-08
        from skillhub_cli.application.auth_usecases import EnsureAuthUseCase
        from skillhub_cli.domain.config import CliConfig

        mock_cm.return_value.load.return_value = CliConfig()

        now = time.time()
        expired_token = TokenPair("old-at", "old-rt", now - 60, now + 1800)
        new_token = TokenPair("new-at", "new-rt", now + 300, now + 1800)

        store = MagicMock()
        store.load.return_value = expired_token
        auth = MagicMock()
        auth.refresh_token.return_value = new_token

        uc = EnsureAuthUseCase(auth, store)
        result = uc.execute()
        assert result == "new-at"
        store.save.assert_called_once_with(new_token)
