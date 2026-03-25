"""Local ~/.skillhub/config.toml — discover registry URLs from a running API."""

from __future__ import annotations

import click
import httpx

from skillhub_cli.domain.config import CliConfig
from skillhub_cli.infrastructure.config_manager import ConfigManager
from skillhub_cli.rich_utils import console, print_error, print_success


def _normalize_api_base(url: str) -> str:
    u = url.strip().rstrip("/")
    for suf in ("/api/v1", "/api"):
        if u.endswith(suf):
            u = u[: -len(suf)].rstrip("/")
    return u


@click.group("config")
def config_group() -> None:
    """Inspect or update local CLI configuration (~/.skillhub/config.toml)."""


@config_group.command("discover")
@click.argument("base_url")
def discover_cmd(base_url: str) -> None:
    """Fetch registry_url + keycloak_url from GET /api/v1/public/cli-config and save.

    BASE_URL is the same origin you open in the browser (e.g. http://demo.example.com),
    without the /api/v1 path.
    """
    base = _normalize_api_base(base_url)
    endpoint = f"{base}/api/v1/public/cli-config"
    try:
        resp = httpx.get(endpoint, timeout=30.0)
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        print_error(f"HTTP {exc.response.status_code} from {endpoint}")
        raise SystemExit(1) from exc
    except httpx.RequestError as exc:
        print_error(f"Request failed: {exc}")
        raise SystemExit(1) from exc

    data = resp.json()
    reg = (data.get("registry_url") or "").strip().rstrip("/")
    kc = (data.get("keycloak_url") or "").strip().rstrip("/")
    if not reg or not kc:
        print_error("Server response missing registry_url or keycloak_url.")
        raise SystemExit(1)

    mgr = ConfigManager()
    prior = mgr.load()
    mgr.save(CliConfig(registry_url=reg, keycloak_url=kc, default_agent=prior.default_agent))
    print_success("Saved ~/.skillhub/config.toml")
    console.print(f"  registry_url  = {reg}")
    console.print(f"  keycloak_url  = {kc}")
    console.print(
        "[dim]Environment variables SKILLHUB_REGISTRY_URL / SKILLHUB_KEYCLOAK_URL "
        "still override these when set.[/dim]"
    )


@config_group.command("show")
def show_cmd() -> None:
    """Print effective configuration (after env overrides)."""
    cfg = ConfigManager().load()
    console.print(f"registry_url   = {cfg.registry_url}")
    console.print(f"keycloak_url   = {cfg.keycloak_url}")
    console.print(f"default_agent  = {cfg.default_agent}")
