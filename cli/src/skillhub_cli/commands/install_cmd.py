"""Click install command."""

from __future__ import annotations

from pathlib import Path

import click

from skillhub_cli.core.errors import (
    DependencyResolutionError,
    IntegrityError,
    PackageNotFoundError,
    SkillHubCLIError,
)
from skillhub_cli.infrastructure.agent_layout import AgentLayoutAdapter
from skillhub_cli.infrastructure.artifact_fetcher import ArtifactFetcher
from skillhub_cli.infrastructure.info_client import InfoClient
from skillhub_cli.infrastructure.install_registry import InstallRegistry
from skillhub_cli.infrastructure.resolve_client import ResolveClient
from skillhub_cli.application.install_usecase import InstallUseCase
from skillhub_cli.rich_utils import print_error, print_success, print_warning


def _parse_spec(spec: str) -> tuple[str, str | None]:
    if "@" in spec:
        parts = spec.split("@", 1)
        return parts[0], parts[1]
    return spec, None


@click.command()
@click.argument("spec")
@click.option(
    "--agent",
    type=click.Choice(["cursor", "claude-code"], case_sensitive=False),
    default=None,
    help="Target agent format (auto-detected if omitted).",
)
@click.option("--skip-deps", is_flag=True, help="Skip dependency installation.")
@click.option("-y", "--yes", is_flag=True, help="Skip overwrite confirmation.")
@click.pass_context
def install(ctx: click.Context, spec: str, agent: str | None, skip_deps: bool, yes: bool) -> None:
    """Install a skill: skillhub install <name>[@version]"""
    name, version = _parse_spec(spec)
    project_dir = Path.cwd()

    if not agent:
        agent = AgentLayoutAdapter.detect(project_dir)

    registry = InstallRegistry()
    if registry.is_installed(project_dir, name) and not yes:
        if not click.confirm(f"'{name}' is already installed. Overwrite?"):
            click.echo("Aborted.")
            return

    api_client = ctx.obj.get("api_client") if ctx.obj else None
    if api_client is None:
        from skillhub_cli.infrastructure.http_client import create_api_client
        config = ctx.obj["config"] if ctx.obj else None
        if config is None:
            print_error("No configuration found. Run 'skillhub login' first.")
            raise SystemExit(1)
        api_client = create_api_client(config)

    resolved_version = version
    if resolved_version is None:
        info_client = InfoClient(api_client)
        try:
            data = info_client.get_skill(name)
        except PackageNotFoundError as exc:
            print_error(str(exc))
            raise SystemExit(1) from exc
        except SkillHubCLIError as exc:
            print_error(str(exc))
            raise SystemExit(1) from exc
        resolved_version = data.get("latest_version")
        if not resolved_version:
            print_error(f"'{name}' has no published versions.")
            raise SystemExit(1)

    use_case = InstallUseCase(
        resolver=ResolveClient(api_client),
        fetcher=ArtifactFetcher(api_client),
        layout=AgentLayoutAdapter(),
        registry=registry,
    )

    try:
        installed = use_case.execute(name, str(resolved_version), agent, skip_deps, project_dir)
        print_success(f"Installed {len(installed)} package(s): {', '.join(installed)}")
    except PackageNotFoundError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
    except IntegrityError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
    except DependencyResolutionError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
    except SkillHubCLIError as exc:
        print_error(str(exc))
        raise SystemExit(1) from exc
