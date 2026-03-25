"""Click list command — show installed skills."""

from __future__ import annotations

from pathlib import Path

import click
from rich.table import Table

from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.rich_utils import console


@click.command("list")
@click.option("--global", "global_", is_flag=True, help="List globally installed skills.")
def list_cmd(global_: bool) -> None:
    """List installed skills."""
    if global_:
        project_dir = Path.home()
    else:
        project_dir = Path.cwd()

    registry = InstallRegistry()
    records = registry.load(project_dir)

    if not records:
        scope = "globally" if global_ else "in this project"
        console.print(f"No skills installed {scope}.")
        return

    table = Table(title="Installed skills" + (" (global)" if global_ else ""))
    table.add_column("Name", style="cyan")
    table.add_column("Version")
    table.add_column("Agent")
    table.add_column("Installed at")

    for rec in records.values():
        table.add_row(rec.name, rec.version, rec.agent_type, rec.installed_at)

    console.print(table)
