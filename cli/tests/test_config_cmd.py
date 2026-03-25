"""Tests for skillhub config discover / show."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from skillhub_cli.main import cli


def test_config_discover_writes_toml(tmp_path: Path) -> None:
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "registry_url": "https://hub.example",
        "keycloak_url": "https://hub.example/auth",
    }
    resp.raise_for_status = MagicMock()

    with (
        patch("skillhub_cli.infrastructure.config_manager.Path.home", return_value=tmp_path),
        patch("skillhub_cli.commands.config_cmd.httpx.get", return_value=resp) as mock_get,
    ):
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "discover", "https://hub.example"])

    assert result.exit_code == 0, result.output
    mock_get.assert_called_once()
    assert "/api/v1/public/cli-config" in mock_get.call_args[0][0]
    cfg = (tmp_path / ".skillhub" / "config.toml").read_text(encoding="utf-8")
    assert "https://hub.example" in cfg
    assert "https://hub.example/auth" in cfg


def test_config_show_runs(tmp_path: Path) -> None:
    with patch("skillhub_cli.infrastructure.config_manager.Path.home", return_value=tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["config", "show"])
    assert result.exit_code == 0
    assert "registry_url" in result.output
