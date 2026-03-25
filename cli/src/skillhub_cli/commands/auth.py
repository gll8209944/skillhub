"""login / logout / whoami CLI commands."""

from __future__ import annotations

import click
from rich.table import Table

from skillhub_cli.application.auth_usecases import (
    LoginUseCase,
    LogoutUseCase,
    WhoAmIUseCase,
)
from skillhub_cli.core.errors import AuthenticationError, SkillHubCLIError
from skillhub_cli.rich_utils import (
    console,
    create_spinner,
    print_error,
    print_panel,
    print_success,
)


@click.command()
@click.pass_context
def login(ctx: click.Context) -> None:
    """Login to SkillHub registry via Device Authorization Grant."""
    auth_port = ctx.obj["auth_port"]
    store = ctx.obj["token_store"]
    use_case = LoginUseCase(auth_port, store)

    try:
        with create_spinner("Initiating device login..."):
            device_resp = use_case.initiate()

        print_panel(
            f"Visit: [link]{device_resp.verification_uri}[/link]\n"
            f"Code:  [bold]{device_resp.user_code}[/bold]",
            title="Device Authorization",
        )

        with create_spinner("Waiting for authorization..."):
            use_case.complete(device_resp.device_code, device_resp.interval)

        print_success("Logged in successfully!")
    except AuthenticationError as exc:
        print_error(str(exc))
        raise SystemExit(1)
    except SkillHubCLIError as exc:
        print_error(str(exc))
        raise SystemExit(1)


@click.command()
@click.pass_context
def logout(ctx: click.Context) -> None:
    """Logout and clear stored credentials."""
    LogoutUseCase(ctx.obj["token_store"]).execute()
    print_success("Logged out.")


@click.command()
@click.pass_context
def whoami(ctx: click.Context) -> None:
    """Display current user information."""
    info = WhoAmIUseCase(ctx.obj["token_store"]).execute()
    if info is None:
        print_error("Not logged in. Run 'skillhub login' first.")
        raise SystemExit(1)
    table = Table(title="Current User")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Username", info.preferred_username)
    table.add_row("Email", info.email or "N/A")
    table.add_row("Roles", ", ".join(info.realm_roles))
    if info.name:
        table.add_row("Name", info.name)
    console.print(table)
