"""Click update command — update installed skills to latest version."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import click

from skillhub_cli.core.errors import PackageNotFoundError, SkillHubCLIError
from skillhub_cli.infrastructure.agent_layout import AgentLayoutAdapter
from skillhub_cli.infrastructure.artifact_fetcher import ArtifactFetcher
from skillhub_cli.infrastructure.info_client import InfoClient
from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.domain.install import InstalledRecord
from skillhub_cli.rich_utils import print_error, print_success, print_warning

from rich.table import Table
from rich.console import Console

_console = Console()


def compute_update_plan(
    records: dict[str, InstalledRecord],
    info_client: InfoClient,
    name: str | None = None,
) -> list[tuple[str, str, str]]:
    """Return list of (name, current_version, latest_version) for updatable skills."""
    targets = [name] if name else list(records.keys())
    plan: list[tuple[str, str, str]] = []
    for skill_name in targets:
        rec = records.get(skill_name)
        if rec is None:
            raise PackageNotFoundError(skill_name)
        try:
            data = info_client.get_skill(skill_name)
        except PackageNotFoundError:
            continue
        latest = data.get("latest_version", data.get("version", rec.version))
        if latest != rec.version:
            plan.append((skill_name, rec.version, latest))
    return plan


@click.command()
@click.argument("name", required=False)
@click.option("--dry-run", is_flag=True, help="Show update plan without applying.")
@click.option("-y", "--yes", is_flag=True, help="Skip confirmation prompt.")
@click.pass_context
def update(ctx: click.Context, name: str | None, dry_run: bool, yes: bool) -> None:
    """Update installed skill(s) to the latest version."""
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
            print_error("No configuration found.")
            raise SystemExit(1)
        api_client = create_api_client(config)

    info_client = InfoClient(api_client)

    try:
        plan = compute_update_plan(records, info_client, name)
    except PackageNotFoundError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc

    if not plan:
        print_success("All skills are up to date.")
        return

    table = Table(title="Update Plan")
    table.add_column("Skill", style="cyan")
    table.add_column("Current", style="yellow")
    table.add_column("Latest", style="green")
    for skill_name, current, latest in plan:
        table.add_row(skill_name, current, latest)
    _console.print(table)

    if dry_run:
        return

    if not yes and not click.confirm("Apply updates?"):
        click.echo("Aborted.")
        return

    fetcher = ArtifactFetcher(api_client)
    layout = AgentLayoutAdapter()

    for skill_name, _current, latest in plan:
        rec = records[skill_name]
        target_dir = layout.install_path(project_dir, skill_name, rec.agent_type)
        try:
            data = fetcher.download_verified(skill_name, latest)
        except SkillHubCLIError as exc:
            print_error(f"Failed to download {skill_name}@{latest}: {exc}")
            continue
        layout.extract(data, target_dir)
        updated_record = InstalledRecord(
            name=skill_name,
            version=latest,
            agent_type=rec.agent_type,
            installed_at=datetime.now(timezone.utc).isoformat(),
            dependencies=rec.dependencies,
        )
        registry.add(project_dir, updated_record)
        print_success(f"Updated {skill_name}: {_current} → {latest}")
