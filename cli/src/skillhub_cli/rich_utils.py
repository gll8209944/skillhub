"""Rich console helpers — spinner, panel, styled output."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from rich.console import Console
from rich.panel import Panel
from rich.status import Status

console = Console()


@contextmanager
def create_spinner(message: str) -> Iterator[Status]:
    with console.status(message, spinner="dots") as status:
        yield status


def print_panel(text: str, *, title: str = "") -> None:
    console.print(Panel(text, title=title, border_style="blue"))


def print_success(msg: str) -> None:
    console.print(f"[green]✓[/green] {msg}")


def print_error(msg: str) -> None:
    console.print(f"[red]✗[/red] {msg}")


def print_warning(msg: str) -> None:
    console.print(f"[yellow]![/yellow] {msg}")
