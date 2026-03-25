"""Click info command — skill detail display."""

from __future__ import annotations

import click
import httpx
from rich.table import Table

from skillhub_cli.core.errors import PackageNotFoundError, SkillHubCLIError
from skillhub_cli.infrastructure.info_client import InfoClient
from skillhub_cli.rich_utils import console, print_error, print_panel


@click.command()
@click.argument("name")
@click.option("--versions", is_flag=True, help="Show version history.")
@click.pass_context
def info(ctx: click.Context, name: str, versions: bool) -> None:
    """Show details for a skill."""
    obj = ctx.ensure_object(dict)
    http_client = obj.get("api_client")
    if http_client is None:
        config = obj.get("config")
        base_url = config.registry_url if config else "http://localhost:8000"
        http_client = httpx.Client(base_url=base_url, timeout=30.0)

    client = InfoClient(http_client)

    if versions:
        try:
            ver_list = client.get_versions(name)
        except PackageNotFoundError as exc:
            print_error(str(exc))
            raise SystemExit(1) from exc
        except SkillHubCLIError as exc:
            print_error(str(exc))
            raise SystemExit(1) from exc

        table = Table(title=f"Versions of '{name}'")
        table.add_column("Version", style="cyan")
        table.add_column("Created")
        table.add_column("Changelog")

        for v in ver_list:
            table.add_row(
                v.get("version", ""),
                v.get("created_at", ""),
                v.get("changelog", "")[:80],
            )

        console.print(table)
        return

    try:
        data = client.get_skill(name)
    except PackageNotFoundError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
    except SkillHubCLIError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc

    lines = [
        f"[bold]{data.get('name', name)}[/bold]  v{data.get('latest_version', '?')}",
        f"Author: {data.get('author', '?')}",
        f"Downloads: {data.get('downloads', 0)}",
        f"Description: {data.get('description', '')}",
    ]
    deps = data.get("dependencies", [])
    if deps:
        lines.append(f"Dependencies: {', '.join(str(d) for d in deps)}")

    print_panel("\n".join(lines), title=f"Skill: {name}")
