"""Click command: skillhub init."""

from __future__ import annotations

from pathlib import Path

import click

from skillhub_cli.application.init_usecase import InitUseCase
from skillhub_cli.rich_utils import print_error, print_success


@click.command("init")
@click.argument("name")
@click.option(
    "--template",
    "-t",
    type=click.Choice(["basic", "with-deps", "orchestrator"], case_sensitive=False),
    default="basic",
    help="Project template to use.",
)
def init(name: str, template: str) -> None:
    """Create a new Skill project scaffold."""
    target = Path.cwd() / name
    if target.exists():
        print_error(f"Directory '{name}' already exists.")
        raise SystemExit(1)
    try:
        InitUseCase().execute(name, template, target)
    except Exception as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
    print_success(f"Skill project '{name}' created at {target}")
