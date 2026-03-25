"""TC-10-13 ~ TC-10-17: KeycloakDeviceAuth tests."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx
import pytest

from skillhub_cli.core.errors import AuthenticationError
from skillhub_cli.infrastructure.keycloak_auth import KeycloakDeviceAuth


def _mock_client() -> MagicMock:
    return MagicMock(spec=httpx.Client)


class TestKeycloakDeviceAuth:
    def test_initiate_success(self) -> None:  # TC-10-13
        client = _mock_client()
        resp = MagicMock()
        resp.json.return_value = {
            "device_code": "dc-1",
            "user_code": "ABCD-EFGH",
            "verification_uri": "https://kc/device",
            "verification_uri_complete": "https://kc/device?user_code=ABCD-EFGH",
            "expires_in": 600,
            "interval": 5,
        }
        resp.raise_for_status = MagicMock()
        client.post.return_value = resp

        auth = KeycloakDeviceAuth("http://kc:8080", http_client=client)
        dr = auth.initiate_device_auth()
        assert dr.device_code == "dc-1"
        assert dr.user_code == "ABCD-EFGH"

    def test_poll_pending_then_success(self) -> None:  # TC-10-14
        client = _mock_client()
        pending_resp = MagicMock()
        pending_resp.status_code = 400
        pending_resp.json.return_value = {"error": "authorization_pending"}

        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.json.return_value = {
            "access_token": "at",
            "refresh_token": "rt",
            "expires_in": 300,
            "refresh_expires_in": 1800,
            "token_type": "Bearer",
        }
        client.post.side_effect = [pending_resp, ok_resp]

        auth = KeycloakDeviceAuth("http://kc:8080", http_client=client)
        import skillhub_cli.infrastructure.keycloak_auth as mod
        original_sleep = __import__("time").sleep
        mod.time.sleep = lambda _: None  # type: ignore[attr-defined]
        try:
            token = auth.poll_token("dc-1", 0)
        finally:
            mod.time.sleep = original_sleep  # type: ignore[attr-defined]
        assert token.access_token == "at"

    def test_poll_slow_down(self) -> None:  # TC-10-15
        client = _mock_client()
        slow = MagicMock()
        slow.status_code = 400
        slow.json.return_value = {"error": "slow_down"}

        ok = MagicMock()
        ok.status_code = 200
        ok.json.return_value = {
            "access_token": "at",
            "refresh_token": "rt",
            "expires_in": 300,
            "refresh_expires_in": 1800,
        }
        client.post.side_effect = [slow, ok]

        auth = KeycloakDeviceAuth("http://kc:8080", http_client=client)
        import skillhub_cli.infrastructure.keycloak_auth as mod
        original_sleep = mod.time.sleep
        calls: list[int] = []
        mod.time.sleep = lambda s: calls.append(s)  # type: ignore[attr-defined]
        try:
            auth.poll_token("dc-1", 5)
        finally:
            mod.time.sleep = original_sleep  # type: ignore[attr-defined]
        assert calls[0] == 6  # interval incremented from 5 → 6

    def test_poll_error(self) -> None:  # TC-10-16
        client = _mock_client()
        err_resp = MagicMock()
        err_resp.status_code = 400
        err_resp.json.return_value = {"error": "access_denied", "error_description": "user denied"}
        client.post.return_value = err_resp

        auth = KeycloakDeviceAuth("http://kc:8080", http_client=client)
        with pytest.raises(AuthenticationError, match="user denied"):
            auth.poll_token("dc-1", 5)

    def test_refresh_success(self) -> None:  # TC-10-17
        client = _mock_client()
        resp = MagicMock()
        resp.status_code = 200
        resp.raise_for_status = MagicMock()
        resp.json.return_value = {
            "access_token": "new-at",
            "refresh_token": "new-rt",
            "expires_in": 300,
            "refresh_expires_in": 1800,
        }
        client.post.return_value = resp

        auth = KeycloakDeviceAuth("http://kc:8080", http_client=client)
        token = auth.refresh_token("old-rt")
        assert token.access_token == "new-at"
