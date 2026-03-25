"""Click deps command — dependency tree visualisation."""

from __future__ import annotations

from pathlib import Path

import click

from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.rich_utils import console, print_error


def _build_tree(records: dict, name: str, indent: int = 0, visited: set | None = None) -> list[str]:
    if visited is None:
        visited = set()
    if name in visited:
        return [f"{'  ' * indent}{name} (circular)"]
    visited.add(name)
    lines = [f"{'  ' * indent}{name}"]
    rec = records.get(name)
    if rec:
        for dep in rec.dependencies:
            lines.extend(_build_tree(records, dep, indent + 1, visited))
    return lines


def _flat_deps(records: dict, name: str, collected: set | None = None) -> list[str]:
    if collected is None:
        collected = set()
    rec = records.get(name)
    if not rec:
        return []
    for dep in rec.dependencies:
        if dep not in collected:
            collected.add(dep)
            _flat_deps(records, dep, collected)
    return sorted(collected)


def _reverse_deps(records: dict, name: str) -> list[str]:
    return sorted(
        rec.name for rec in records.values() if name in rec.dependencies
    )


@click.command()
@click.argument("name")
@click.option("--flat", is_flag=True, help="Flat dependency list.")
@click.option("--reverse", is_flag=True, help="Show reverse dependencies.")
def deps(name: str, flat: bool, reverse: bool) -> None:
    """Show dependency tree for an installed skill."""
    project_dir = Path.cwd()
    registry = InstallRegistry()
    records = registry.load(project_dir)

    if name not in records:
        print_error(f"'{name}' is not installed in this project.")
        raise SystemExit(1)

    if reverse:
        rev = _reverse_deps(records, name)
        if rev:
            console.print(f"Packages that depend on [cyan]{name}[/cyan]:")
            for r in rev:
                console.print(f"  {r}")
        else:
            console.print(f"No packages depend on [cyan]{name}[/cyan].")
        return

    if flat:
        deps_list = _flat_deps(records, name)
        if deps_list:
            console.print(f"Dependencies of [cyan]{name}[/cyan] (flat):")
            for d in deps_list:
                console.print(f"  {d}")
        else:
            console.print(f"[cyan]{name}[/cyan] has no dependencies.")
        return

    tree_lines = _build_tree(records, name)
    console.print(f"Dependency tree for [cyan]{name}[/cyan]:")
    for line in tree_lines:
        console.print(line)
