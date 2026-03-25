"""Public, unauthenticated hints for CLI / tooling (no secrets)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from skillhub.config import settings

router = APIRouter(tags=["public"])


@router.get("/public/cli-config")
async def cli_installer_config(request: Request) -> dict[str, str]:
    """Return API base + Keycloak base for local `skillhub config discover <url>`.

    - *registry_url*: SkillHub HTTP API origin (same host the request hit, unless overridden).
    - *keycloak_url*: Keycloak **root** as seen by clients (scheme+host[+port], no /realms/...).

    Behind reverse proxy, set SKILLHUB_PUBLIC_API_BASE_URL / SKILLHUB_PUBLIC_KEYCLOAK_URL
    so clients receive correct public URLs.
    """
    registry = settings.public_api_base_url.strip().rstrip("/")
    if not registry:
        registry = str(request.base_url).rstrip("/")

    keycloak = settings.public_keycloak_url.strip().rstrip("/")
    if not keycloak:
        keycloak = settings.keycloak_url.rstrip("/")

    return {
        "registry_url": registry,
        "keycloak_url": keycloak,
    }
