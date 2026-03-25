"""TC-10-18 ~ TC-10-24: Auth use-case tests."""

from __future__ import annotations

import time
from unittest.mock import MagicMock

import pytest

from skillhub_cli.application.auth_usecases import (
    EnsureAuthUseCase,
    LoginUseCase,
    LogoutUseCase,
    WhoAmIUseCase,
)
from skillhub_cli.application.ports import DeviceAuthResponse
from skillhub_cli.core.errors import NotLoggedInError, SessionExpiredError
from skillhub_cli.domain.token import TokenPair


class TestLoginUseCase:
    def test_full_flow(self, valid_token: TokenPair) -> None:  # TC-10-18
        auth = MagicMock()
        store = MagicMock()
        dar = DeviceAuthResponse("dc", "ABCD", "https://kc/device", None, 600, 5)
        auth.initiate_device_auth.return_value = dar
        auth.poll_token.return_value = valid_token

        uc = LoginUseCase(auth, store)
        resp = uc.initiate()
        assert resp.device_code == "dc"

        token = uc.complete("dc", 5)
        auth.poll_token.assert_called_once_with("dc", 5)
        store.save.assert_called_once_with(valid_token)
        assert token is valid_token


class TestLogoutUseCase:
    def test_clear(self) -> None:  # TC-10-19
        store = MagicMock()
        LogoutUseCase(store).execute()
        store.clear.assert_called_once()


class TestWhoAmIUseCase:
    def test_logged_in(self, valid_token: TokenPair) -> None:  # TC-10-20
        store = MagicMock()
        store.load.return_value = valid_token
        info = WhoAmIUseCase(store).execute()
        assert info is not None
        assert info.preferred_username == "alice"

    def test_not_logged_in(self) -> None:  # TC-10-21
        store = MagicMock()
        store.load.return_value = None
        assert WhoAmIUseCase(store).execute() is None


class TestEnsureAuthUseCase:
    def test_valid_token(self, valid_token: TokenPair) -> None:  # TC-10-22
        auth = MagicMock()
        store = MagicMock()
        store.load.return_value = valid_token
        result = EnsureAuthUseCase(auth, store).execute()
        assert result == valid_token.access_token
        auth.refresh_token.assert_not_called()

    def test_access_expired_refresh_ok(self, expired_access_token: TokenPair) -> None:  # TC-10-23
        auth = MagicMock()
        store = MagicMock()
        store.load.return_value = expired_access_token
        new_token = TokenPair("new-at", "new-rt", time.time() + 300, time.time() + 1800)
        auth.refresh_token.return_value = new_token

        result = EnsureAuthUseCase(auth, store).execute()
        assert result == "new-at"
        store.save.assert_called_once_with(new_token)

    def test_refresh_expired(self, expired_refresh_token: TokenPair) -> None:  # TC-10-24
        auth = MagicMock()
        store = MagicMock()
        store.load.return_value = expired_refresh_token
        with pytest.raises(SessionExpiredError):
            EnsureAuthUseCase(auth, store).execute()

    def test_no_token(self) -> None:
        auth = MagicMock()
        store = MagicMock()
        store.load.return_value = None
        with pytest.raises(NotLoggedInError):
            EnsureAuthUseCase(auth, store).execute()
