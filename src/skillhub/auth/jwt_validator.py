"""JWT token validation against Keycloak JWKS."""

from __future__ import annotations

import structlog
from jose import JWTError, jwt

from skillhub.auth.jwks_provider import JWKSProvider
from skillhub.auth.models import Principal, Role

logger = structlog.get_logger()


class JWTValidator:
    """Decodes and validates a JWT using Keycloak JWKS keys."""

    def __init__(self, jwks_provider: JWKSProvider, audience: str, algorithm: str = "RS256") -> None:
        self._jwks = jwks_provider
        self._audience = audience
        self._algorithm = algorithm

    async def validate(self, token: str) -> Principal:
        headers = jwt.get_unverified_headers(token)
        kid = headers.get("kid")
        if not kid:
            raise JWTError("Token header missing 'kid'")

        key = await self._jwks.get_signing_key(kid)

        payload = jwt.decode(
            token,
            key,
            algorithms=[self._algorithm],
            audience=self._audience,
            options={"verify_exp": True, "verify_aud": True},
        )

        roles = _extract_roles(payload, self._audience)

        return Principal(
            sub=payload.get("sub", ""),
            username=payload.get("preferred_username", payload.get("sub", "")),
            email=payload.get("email"),
            roles=roles,
        )


def _extract_roles(payload: dict, client_id: str) -> list[Role]:
    """Extract roles from Keycloak token (resource_access and realm_access)."""
    raw_roles: list[str] = []

    resource = payload.get("resource_access", {}).get(client_id, {})
    if isinstance(resource, dict):
        raw_roles.extend(resource.get("roles", []))

    realm = payload.get("realm_access", {})
    if isinstance(realm, dict):
        raw_roles.extend(realm.get("roles", []))

    result: list[Role] = []
    for r in raw_roles:
        try:
            result.append(Role(r))
        except ValueError:
            continue
    return result
