"""CLI entry point — Click group with dependency injection."""

from __future__ import annotations

import click
import httpx

from importlib.metadata import PackageNotFoundError, version as pkg_version


def _cli_package_version() -> str:
    try:
        return pkg_version("skillhub-cli")
    except PackageNotFoundError:
        return "0.1.4"

from skillhub_cli.commands.auth import login, logout, whoami
from skillhub_cli.commands.check_cmd import check
from skillhub_cli.commands.config_cmd import config_group
from skillhub_cli.commands.deps_cmd import deps
from skillhub_cli.commands.info_cmd import info
from skillhub_cli.commands.init_cmd import init
from skillhub_cli.commands.install_cmd import install
from skillhub_cli.commands.list_cmd import list_cmd
from skillhub_cli.commands.outdated_cmd import outdated
from skillhub_cli.commands.publish_cmd import publish
from skillhub_cli.commands.search_cmd import search
from skillhub_cli.commands.uninstall_cmd import uninstall
from skillhub_cli.commands.update_cmd import update
from skillhub_cli.infrastructure.config_manager import ConfigManager
from skillhub_cli.infrastructure.keycloak_auth import KeycloakDeviceAuth
from skillhub_cli.infrastructure.token_store import TokenStore
from skillhub_cli.rich_utils import console


@click.group()
@click.version_option(version=_cli_package_version(), prog_name="skillhub")
@click.pass_context
def cli(ctx: click.Context) -> None:
    """SkillHub CLI - Skill package manager for Cursor & Claude Code."""
    ctx.ensure_object(dict)
    config_mgr = ConfigManager()
    config = config_mgr.load()
    ctx.obj["config"] = config
    ctx.obj["token_store"] = TokenStore()
    ctx.obj["auth_port"] = KeycloakDeviceAuth(
        keycloak_url=config.keycloak_url,
        http_client=httpx.Client(timeout=30.0),
    )


cli.add_command(login)
cli.add_command(logout)
cli.add_command(whoami)
cli.add_command(init)
cli.add_command(install)
cli.add_command(publish)
cli.add_command(search)
cli.add_command(info)
cli.add_command(list_cmd)
cli.add_command(deps)
cli.add_command(check)
cli.add_command(config_group, name="config")
cli.add_command(outdated)
cli.add_command(uninstall)
cli.add_command(update)


@cli.command()
def health() -> None:
    """Check SkillHub CLI readiness."""
    console.print("[green]SkillHub CLI is ready.[/green]")


if __name__ == "__main__":
    cli()
