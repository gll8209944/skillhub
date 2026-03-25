"""Click check command — consistency scan for installed skills."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import click

from skillhub_cli.domain.install import InstalledRecord
from skillhub_cli.infrastructure.agent_layout import AgentLayoutAdapter
from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.rich_utils import print_error, print_success, print_warning

from rich.table import Table
from rich.console import Console

_console = Console()


@dataclass
class Issue:
    severity: str  # "error" | "warning"
    skill: str
    problem: str
    suggestion: str


def run_checks(
    records: dict[str, InstalledRecord],
    project_dir: Path,
) -> list[Issue]:
    """Scan for missing dirs, missing deps, version conflicts."""
    issues: list[Issue] = []

    for name, rec in records.items():
        install_dir = AgentLayoutAdapter.install_path(project_dir, name, rec.agent_type)
        if not install_dir.exists():
            issues.append(Issue(
                severity="error",
                skill=name,
                problem="Installation directory missing",
                suggestion=f"Run: skillhub install {name}",
            ))

        for dep in rec.dependencies:
            if dep not in records:
                issues.append(Issue(
                    severity="error",
                    skill=name,
                    problem=f"Missing dependency: {dep}",
                    suggestion=f"Run: skillhub install {dep}",
                ))

    dep_versions: dict[str, set[str]] = {}
    for name, rec in records.items():
        for dep in rec.dependencies:
            dep_rec = records.get(dep)
            if dep_rec:
                dep_versions.setdefault(dep, set()).add(dep_rec.version)

    for dep, versions in dep_versions.items():
        if len(versions) > 1:
            issues.append(Issue(
                severity="warning",
                skill=dep,
                problem=f"Multiple versions referenced: {', '.join(sorted(versions))}",
                suggestion=f"Run: skillhub update {dep}",
            ))

    return issues


@click.command()
def check() -> None:
    """Scan for dependency conflicts, missing deps, and corrupted installs."""
    project_dir = Path.cwd()
    registry = InstallRegistry()
    records = registry.load(project_dir)

    if not records:
        print_warning("No skills installed. Nothing to check.")
        return

    issues = run_checks(records, project_dir)

    if not issues:
        print_success("All installed skills are consistent. No issues found.")
        return

    table = Table(title="Issues Found")
    table.add_column("Severity", style="bold")
    table.add_column("Skill", style="cyan")
    table.add_column("Problem")
    table.add_column("Suggestion", style="green")
    for issue in issues:
        sev_style = "red" if issue.severity == "error" else "yellow"
        table.add_row(
            f"[{sev_style}]{issue.severity.upper()}[/{sev_style}]",
            issue.skill,
            issue.problem,
            issue.suggestion,
        )
    _console.print(table)
    print_warning(f"Found {len(issues)} issue(s).")
