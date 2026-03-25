"""Application-layer port protocols — depend only on domain models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from skillhub_cli.domain.token import TokenPair

if TYPE_CHECKING:
    from skillhub_cli.domain.manifest import SkillManifest


@dataclass(frozen=True)
class DeviceAuthResponse:
    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str | None
    expires_in: int
    interval: int


class AuthPort(Protocol):
    def initiate_device_auth(self) -> DeviceAuthResponse: ...

    def poll_token(self, device_code: str, interval: int) -> TokenPair: ...

    def refresh_token(self, refresh_token: str) -> TokenPair: ...


class TokenStorePort(Protocol):
    def save(self, token: TokenPair) -> None: ...

    def load(self) -> TokenPair | None: ...

    def clear(self) -> None: ...


class PublishPort(Protocol):
    def create_skill(self, manifest: SkillManifest) -> dict: ...

    def upload_version(
        self, name: str, version: str, tarball: bytes, sha256: str
    ) -> dict: ...
