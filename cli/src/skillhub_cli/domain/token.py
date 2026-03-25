"""Token domain models — pure data, no IO."""

from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_at: float
    refresh_expires_at: float
    token_type: str = "Bearer"

    def is_access_expired(self, buffer_seconds: int = 30) -> bool:
        return time.time() >= (self.expires_at - buffer_seconds)

    def is_refresh_expired(self) -> bool:
        return time.time() >= self.refresh_expires_at


@dataclass(frozen=True)
class UserInfo:
    sub: str
    preferred_username: str
    email: str | None
    realm_roles: list[str]
    name: str | None = None
