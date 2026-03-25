"""JWKS provider that fetches and caches Keycloak signing keys."""

from __future__ import annotations

import time
from typing import Any

import httpx
import structlog
from jose import jwk

logger = structlog.get_logger()


class JWKSProvider:
    """Fetches JWKS from Keycloak and caches keys with a configurable TTL."""

    def __init__(self, keycloak_url: str, realm: str, cache_ttl: int = 3600) -> None:
        self._jwks_url = f"{keycloak_url.rstrip('/')}/realms/{realm}/protocol/openid-connect/certs"
        self._cache_ttl = cache_ttl
        self._keys: dict[str, Any] = {}
        self._last_refresh: float = 0.0

    async def get_signing_key(self, kid: str) -> Any:
        if kid in self._keys and not self._is_expired():
            return self._keys[kid]

        await self.refresh()

        if kid not in self._keys:
            raise ValueError(f"Key '{kid}' not found in JWKS")
        return self._keys[kid]

    async def refresh(self) -> None:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(self._jwks_url)
                resp.raise_for_status()

            data = resp.json()
            self._keys = {}
            for key_data in data.get("keys", []):
                kid = key_data.get("kid")
                if kid:
                    self._keys[kid] = jwk.construct(key_data)

            self._last_refresh = time.monotonic()
            logger.info("jwks_refreshed", key_count=len(self._keys))
        except Exception as exc:
            logger.warning("jwks_refresh_failed", error=str(exc), url=self._jwks_url)
            raise

    def _is_expired(self) -> bool:
        return (time.monotonic() - self._last_refresh) > self._cache_ttl
