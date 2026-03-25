"""Click outdated command — list skills with newer versions available."""

from __future__ import annotations

from pathlib import Path

import click

from skillhub_cli.core.errors import PackageNotFoundError, SkillHubCLIError
from skillhub_cli.infrastructure.info_client import InfoClient
from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.rich_utils import print_success, print_warning

from rich.table import Table
from rich.console import Console

_console = Console()


def find_outdated(records: dict, info_client: InfoClient) -> list[tuple[str, str, str]]:
    """Return [(name, current, latest)] for skills with newer versions."""
    outdated: list[tuple[str, str, str]] = []
    for name, rec in records.items():
        try:
            data = info_client.get_skill(name)
        except (PackageNotFoundError, SkillHubCLIError):
            continue
        latest = data.get("latest_version", data.get("version", rec.version))
        if latest != rec.version:
            outdated.append((name, rec.version, latest))
    return outdated


@click.command()
@click.pass_context
def outdated(ctx: click.Context) -> None:
    """Show installed skills that have newer versions available."""
    project_dir = Path.cwd()
    registry = InstallRegistry()
    records = registry.load(project_dir)

    if not records:
        print_warning("No skills installed.")
        return

    api_client = ctx.obj.get("api_client") if ctx.obj else None
    if api_client is None:
        from skillhub_cli.infrastructure.http_client import create_api_client

        config = ctx.obj["config"] if ctx.obj else None
        if config is None:
            from skillhub_cli.rich_utils import print_error

            print_error("No configuration found.")
            raise SystemExit(1)
        api_client = create_api_client(config)

    info_client = InfoClient(api_client)
    results = find_outdated(records, info_client)

    if not results:
        print_success("All installed skills are up to date.")
        return

    table = Table(title="Outdated Skills")
    table.add_column("Skill", style="cyan")
    table.add_column("Current", style="yellow")
    table.add_column("Latest", style="green")
    for name, current, latest in results:
        table.add_row(name, current, latest)
    _console.print(table)
