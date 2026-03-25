"""TOML configuration file manager for ~/.skillhub/config.toml."""

from __future__ import annotations

import os
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from skillhub_cli.defaults import DEFAULT_KEYCLOAK_URL, DEFAULT_REGISTRY_URL
from skillhub_cli.domain.config import CliConfig


def default_config_path() -> Path:
    """Resolve ~/.skillhub/config.toml at call time (supports tests / HOME changes)."""
    return Path.home() / ".skillhub" / "config.toml"


class ConfigManager:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_config_path()

    def load(self) -> CliConfig:
        if not self._path.exists():
            self.save(CliConfig())
        raw = tomllib.loads(self._path.read_text(encoding="utf-8"))
        return CliConfig(
            registry_url=os.environ.get(
                "SKILLHUB_REGISTRY_URL",
                raw.get("registry", {}).get("url", DEFAULT_REGISTRY_URL),
            ),
            default_agent=os.environ.get(
                "SKILLHUB_DEFAULT_AGENT",
                raw.get("defaults", {}).get("agent", "cursor"),
            ),
            keycloak_url=os.environ.get(
                "SKILLHUB_KEYCLOAK_URL",
                raw.get("auth", {}).get("keycloak_url", DEFAULT_KEYCLOAK_URL),
            ),
        )

    def save(self, config: CliConfig) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "[registry]",
            f'url = "{config.registry_url}"',
            "",
            "[defaults]",
            f'agent = "{config.default_agent}"',
            "",
            "[auth]",
            f'keycloak_url = "{config.keycloak_url}"',
            "",
        ]
        self._path.write_text("\n".join(lines), encoding="utf-8")
