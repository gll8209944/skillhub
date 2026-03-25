"""CLI configuration domain model."""

from __future__ import annotations

from dataclasses import dataclass

from skillhub_cli.defaults import DEFAULT_KEYCLOAK_URL, DEFAULT_REGISTRY_URL


@dataclass
class CliConfig:
    registry_url: str = DEFAULT_REGISTRY_URL
    default_agent: str = "cursor"
    keycloak_url: str = DEFAULT_KEYCLOAK_URL
