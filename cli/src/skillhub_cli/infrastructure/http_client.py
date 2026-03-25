"""httpx client factory with auth header injection."""

from __future__ import annotations

from uuid import uuid4

import httpx

from skillhub_cli.application.auth_usecases import EnsureAuthUseCase
from skillhub_cli.core.errors import NotLoggedInError
from skillhub_cli.domain.config import CliConfig


def create_api_client(
    config: CliConfig,
    ensure_auth: EnsureAuthUseCase | None = None,
) -> httpx.Client:
    transport = httpx.HTTPTransport(retries=3)
    client = httpx.Client(
        base_url=config.registry_url,
        timeout=httpx.Timeout(30.0, connect=5.0),
        transport=transport,
        headers={
            "X-Request-ID": str(uuid4()),
            "X-SkillHub-Agent": "cli",
        },
    )
    if ensure_auth is not None:
        try:
            access_token = ensure_auth.execute()
            client.headers["Authorization"] = f"Bearer {access_token}"
        except NotLoggedInError:
            pass
    return client
