"""Click command: skillhub publish."""

from __future__ import annotations

import os
from pathlib import Path

import click

from skillhub_cli.application.publish_usecase import PublishUseCase
from skillhub_cli.core.errors import (
    ManifestNotFoundError,
    ManifestValidationError,
    VersionConflictError,
)
from skillhub_cli.infrastructure.packager import Packager
from skillhub_cli.infrastructure.publish_client import PublishClient
from skillhub_cli.rich_utils import print_error, print_panel, print_success, print_warning


def _format_size(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    elif n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


@click.command("publish")
@click.option("--dry-run", is_flag=True, help="Validate and package only, do not upload.")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt.")
@click.pass_context
def publish(ctx: click.Context, dry_run: bool, yes: bool) -> None:
    """Package and publish the current Skill to the registry."""
    project_dir = Path.cwd()

    api_client = ctx.obj.get("api_client")
    if not api_client and not dry_run and not os.environ.get("SKILLHUB_SKIP_AUTH"):
        print_error("Not authenticated. Please run 'skillhub login' first.")
        raise SystemExit(1)
        
    publisher = PublishClient(api_client) if api_client or os.environ.get("SKILLHUB_SKIP_AUTH") else None  # type: ignore[arg-type]
    use_case = PublishUseCase(Packager(), publisher)  # type: ignore[arg-type]

    try:
        manifest, _ = use_case.validate(project_dir)
    except ManifestNotFoundError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
    except ManifestValidationError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc

    bundle = use_case.package(project_dir)

    print_panel(
        f"[bold]Name:[/bold]    {manifest.name}\n"
        f"[bold]Version:[/bold] {manifest.version}\n"
        f"[bold]Size:[/bold]    {_format_size(bundle.size)}\n"
        f"[bold]Files:[/bold]   {bundle.file_count}\n"
        f"[bold]SHA256:[/bold]  {bundle.sha256[:16]}...",
        title="Package Summary",
    )

    if dry_run:
        print_success("Dry run complete. Package is valid.")
        return

    if not yes and not click.confirm("Publish this package?"):
        print_warning("Publish cancelled.")
        raise SystemExit(0)

    try:
        use_case.publish(manifest, bundle)
    except VersionConflictError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
    except Exception as exc:
        print_error(f"Publish failed: {exc}")
        raise SystemExit(1) from exc

    print_success(f"Published {manifest.name}@{manifest.version}")
