"""Keycloak Device Authorization Grant adapter."""

from __future__ import annotations

import time

import httpx

from skillhub_cli.application.ports import DeviceAuthResponse
from skillhub_cli.core.errors import AuthenticationError
from skillhub_cli.domain.token import TokenPair


class KeycloakDeviceAuth:
    REALM = "skillhub"
    CLIENT_ID = "skillhub-cli"

    def __init__(self, keycloak_url: str, http_client: httpx.Client | None = None) -> None:
        self._base = f"{keycloak_url.rstrip('/')}/realms/{self.REALM}/protocol/openid-connect"
        self._http = http_client or httpx.Client(timeout=30.0)

    def initiate_device_auth(self) -> DeviceAuthResponse:
        resp = self._http.post(
            f"{self._base}/auth/device",
            data={"client_id": self.CLIENT_ID, "scope": "openid profile email"},
        )
        resp.raise_for_status()
        d = resp.json()
        return DeviceAuthResponse(
            device_code=d["device_code"],
            user_code=d["user_code"],
            verification_uri=d["verification_uri"],
            verification_uri_complete=d.get("verification_uri_complete"),
            expires_in=d["expires_in"],
            interval=d.get("interval", 5),
        )

    def poll_token(self, device_code: str, interval: int) -> TokenPair:
        while True:
            resp = self._http.post(
                f"{self._base}/token",
                data={
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                    "client_id": self.CLIENT_ID,
                    "device_code": device_code,
                },
            )
            if resp.status_code == 200:
                return self._parse(resp.json())
            body = resp.json()
            err = body.get("error", "")
            if err == "authorization_pending":
                time.sleep(interval)
            elif err == "slow_down":
                interval += 1
                time.sleep(interval)
            else:
                raise AuthenticationError(body.get("error_description", err or "Unknown error"))

    def refresh_token(self, refresh_token: str) -> TokenPair:
        resp = self._http.post(
            f"{self._base}/token",
            data={
                "grant_type": "refresh_token",
                "client_id": self.CLIENT_ID,
                "refresh_token": refresh_token,
            },
        )
        resp.raise_for_status()
        return self._parse(resp.json())

    @staticmethod
    def _parse(data: dict) -> TokenPair:
        now = time.time()
        return TokenPair(
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_at=now + data["expires_in"],
            refresh_expires_at=now + data.get("refresh_expires_in", data["expires_in"]),
            token_type=data.get("token_type", "Bearer"),
        )
