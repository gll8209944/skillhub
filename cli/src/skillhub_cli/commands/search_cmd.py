"""Click search command — marketplace discovery."""

from __future__ import annotations

import click
import httpx
from rich.table import Table

from skillhub_cli.core.errors import SkillHubCLIError
from skillhub_cli.infrastructure.search_client import DEFAULT_SEARCH_PAGE_SIZE, SearchClient
from skillhub_cli.rich_utils import console, print_error


@click.command()
@click.argument("query")
@click.option("--tags", default=None, help="Comma-separated tag filter.")
@click.option(
    "--sort",
    type=click.Choice(["downloads", "updated", "name"]),
    default="name",
    help="Sort field.",
)
@click.option("--page", default=1, type=int, help="Page number.")
@click.pass_context
def search(ctx: click.Context, query: str, tags: str | None, sort: str, page: int) -> None:
    """Search the SkillHub marketplace."""
    tag_list = [t.strip() for t in tags.split(",")] if tags else None

    obj = ctx.ensure_object(dict)
    http_client = obj.get("api_client")
    if http_client is None:
        config = obj.get("config")
        base_url = config.registry_url if config else "http://localhost:8000"
        http_client = httpx.Client(base_url=base_url, timeout=30.0)

    client = SearchClient(http_client)
    try:
        data = client.search(query, tags=tag_list, sort=sort, page=page)
    except SkillHubCLIError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc

    items = data.get("items", [])
    total = data.get("total", len(items))
    page_size = DEFAULT_SEARCH_PAGE_SIZE
    total_pages = max(1, (total + page_size - 1) // page_size)

    if not items:
        console.print(f"No results for '{query}'.")
        return

    title = (
        f"Search: '{query}' — page {page}/{total_pages}, "
        f"showing {len(items)} of {total} result(s)"
    )
    table = Table(title=title)
    table.add_column("Name", style="cyan")
    table.add_column("Version")
    table.add_column("Description")
    table.add_column("Downloads", justify="right")

    for item in items:
        table.add_row(
            item.get("name", ""),
            item.get("latest_version", item.get("version", "")),
            item.get("description", "")[:60],
            str(item.get("download_count", item.get("downloads", 0))),
        )

    console.print(table)
    if total > len(items) and page < total_pages:
        console.print(
            f"[dim]More on next page: skillhub search {query!r} --page {page + 1}[/dim]"
        )
    elif page > 1:
        console.print(
            f"[dim]Page {page}/{total_pages}; use --page 1 … {total_pages} to navigate.[/dim]"
        )
