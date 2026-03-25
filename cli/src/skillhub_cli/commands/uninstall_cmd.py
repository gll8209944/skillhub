"""Click uninstall command — remove installed skills."""

from __future__ import annotations

import shutil
from pathlib import Path

import click

from skillhub_cli.domain.install import InstalledRecord
from skillhub_cli.infrastructure.agent_layout import AgentLayoutAdapter
from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.rich_utils import print_error, print_success, print_warning


def find_reverse_deps(records: dict[str, InstalledRecord], name: str) -> list[str]:
    """Find skills that list *name* in their dependencies."""
    return [
        rec.name
        for rec in records.values()
        if name in rec.dependencies and rec.name != name
    ]


def find_orphans(
    records: dict[str, InstalledRecord],
    removed_name: str,
) -> list[str]:
    """After removing *removed_name*, find dependencies used only by it."""
    removed_rec = records.get(removed_name)
    if not removed_rec:
        return []

    remaining = {k: v for k, v in records.items() if k != removed_name}

    all_deps_in_use: set[str] = set()
    for rec in remaining.values():
        all_deps_in_use.update(rec.dependencies)

    orphans: list[str] = []
    for dep in removed_rec.dependencies:
        if dep not in all_deps_in_use and dep in remaining:
            orphans.append(dep)
    return orphans


def _remove_skill(
    project_dir: Path,
    name: str,
    records: dict[str, InstalledRecord],
    registry: InstallRegistry,
) -> None:
    rec = records.get(name)
    if rec:
        target_dir = AgentLayoutAdapter.install_path(project_dir, name, rec.agent_type)
        if target_dir.exists():
            shutil.rmtree(target_dir)
    registry.remove(project_dir, name)


@click.command()
@click.argument("name")
@click.option("--prune", is_flag=True, help="Also remove orphaned dependencies.")
@click.option("-y", "--yes", is_flag=True, help="Skip confirmation prompt.")
def uninstall(name: str, prune: bool, yes: bool) -> None:
    """Uninstall a skill: skillhub uninstall <name>"""
    project_dir = Path.cwd()
    registry = InstallRegistry()
    records = registry.load(project_dir)

    if name not in records:
        print_error(f"'{name}' is not installed.")
        raise SystemExit(1)

    reverse = find_reverse_deps(records, name)
    if reverse:
        print_warning(
            f"The following skills depend on '{name}': {', '.join(reverse)}"
        )
        if not yes and not click.confirm("Continue anyway?"):
            click.echo("Aborted.")
            return

    orphans: list[str] = []
    if prune:
        orphans = find_orphans(records, name)

    _remove_skill(project_dir, name, records, registry)
    print_success(f"Uninstalled '{name}'.")

    if prune and orphans:
        fresh_records = registry.load(project_dir)
        for orphan in orphans:
            _remove_skill(project_dir, orphan, fresh_records, registry)
            fresh_records = registry.load(project_dir)
            print_success(f"  Pruned orphan '{orphan}'.")
