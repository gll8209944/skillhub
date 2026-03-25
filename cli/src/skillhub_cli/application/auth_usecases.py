"""Authentication use-cases — orchestrate ports, no IO."""

from __future__ import annotations

import base64
import json

from skillhub_cli.application.ports import AuthPort, DeviceAuthResponse, TokenStorePort
from skillhub_cli.core.errors import NotLoggedInError, SessionExpiredError
from skillhub_cli.domain.token import TokenPair, UserInfo


class LoginUseCase:
    def __init__(self, auth: AuthPort, store: TokenStorePort) -> None:
        self._auth = auth
        self._store = store

    def initiate(self) -> DeviceAuthResponse:
        return self._auth.initiate_device_auth()

    def complete(self, device_code: str, interval: int) -> TokenPair:
        token = self._auth.poll_token(device_code, interval)
        self._store.save(token)
        return token


class LogoutUseCase:
    def __init__(self, store: TokenStorePort) -> None:
        self._store = store

    def execute(self) -> None:
        self._store.clear()


class WhoAmIUseCase:
    def __init__(self, store: TokenStorePort) -> None:
        self._store = store

    def execute(self) -> UserInfo | None:
        token = self._store.load()
        if token is None:
            return None
        return _decode_id_claims(token.access_token)


class EnsureAuthUseCase:
    def __init__(self, auth: AuthPort, store: TokenStorePort) -> None:
        self._auth = auth
        self._store = store

    def execute(self) -> str:
        token = self._store.load()
        if token is None:
            raise NotLoggedInError()
        if token.is_refresh_expired():
            raise SessionExpiredError()
        if token.is_access_expired():
            new = self._auth.refresh_token(token.refresh_token)
            self._store.save(new)
            return new.access_token
        return token.access_token


def _decode_id_claims(access_token: str) -> UserInfo:
    """Decode the JWT payload without verification (used only for display)."""
    payload_b64 = access_token.split(".")[1]
    padded = payload_b64 + "=" * (-len(payload_b64) % 4)
    data = json.loads(base64.urlsafe_b64decode(padded))
    realm_access = data.get("realm_access", {})
    return UserInfo(
        sub=data.get("sub", ""),
        preferred_username=data.get("preferred_username", "unknown"),
        email=data.get("email"),
        realm_roles=realm_access.get("roles", []),
        name=data.get("name"),
    )
