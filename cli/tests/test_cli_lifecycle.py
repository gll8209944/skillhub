"""Integration tests for lifecycle CLI commands (update/uninstall/outdated/check)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from skillhub_cli.main import cli


def _write_registry(tmp_path: Path, data: dict) -> None:
    (tmp_path / ".installed.json").write_text(json.dumps(data), encoding="utf-8")


def _skill_record(name: str, version: str = "1.0.0", deps: list[str] | None = None) -> dict:
    return {
        "name": name,
        "version": version,
        "agent_type": "cursor",
        "installed_at": "2026-01-01T00:00:00Z",
        "dependencies": deps or [],
    }


# ─── UPDATE ───

class TestUpdateCmd:
    def test_update_single(self, tmp_path: Path):
        _write_registry(tmp_path, {"foo": _skill_record("foo", "1.0.0")})
        (tmp_path / ".cursor" / "skills" / "foo").mkdir(parents=True)

        mock_info = MagicMock()
        mock_info.get_skill.return_value = {"latest_version": "2.0.0"}
        mock_fetcher = MagicMock()
        mock_fetcher.download_verified.return_value = b""

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo", "1.0.0")})
            (td_path / ".cursor" / "skills" / "foo").mkdir(parents=True)

            with patch("skillhub_cli.commands.update_cmd.InfoClient", return_value=mock_info), \
                 patch("skillhub_cli.commands.update_cmd.ArtifactFetcher", return_value=mock_fetcher), \
                 patch("skillhub_cli.commands.update_cmd.AgentLayoutAdapter") as mock_layout:
                mock_layout.return_value.install_path.return_value = td_path / ".cursor" / "skills" / "foo"
                mock_layout.return_value.extract.return_value = 1
                result = runner.invoke(cli, ["update", "foo", "-y"], obj={"config": MagicMock(), "api_client": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "Updated" in result.output or "2.0.0" in result.output

    def test_update_dry_run(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo", "1.0.0")})

            mock_info = MagicMock()
            mock_info.get_skill.return_value = {"latest_version": "2.0.0"}

            with patch("skillhub_cli.commands.update_cmd.InfoClient", return_value=mock_info):
                result = runner.invoke(cli, ["update", "--dry-run"], obj={"config": MagicMock(), "api_client": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "Update Plan" in result.output

    def test_update_all_up_to_date(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo", "1.0.0")})

            mock_info = MagicMock()
            mock_info.get_skill.return_value = {"latest_version": "1.0.0"}

            with patch("skillhub_cli.commands.update_cmd.InfoClient", return_value=mock_info):
                result = runner.invoke(cli, ["update"], obj={"config": MagicMock(), "api_client": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "up to date" in result.output

    def test_update_nonexist(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo")})

            mock_info = MagicMock()

            with patch("skillhub_cli.commands.update_cmd.InfoClient", return_value=mock_info):
                result = runner.invoke(cli, ["update", "nonexist"], obj={"config": MagicMock(), "api_client": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code != 0


# ─── UNINSTALL ───

class TestUninstallCmd:
    def test_uninstall_basic(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo")})
            (td_path / ".cursor" / "skills" / "foo").mkdir(parents=True)
            (td_path / ".cursor" / "skills" / "foo" / "SKILL.md").write_text("test")

            result = runner.invoke(cli, ["uninstall", "foo", "-y"], obj={"config": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "Uninstalled" in result.output
            assert not (td_path / ".cursor" / "skills" / "foo").exists()

    def test_uninstall_with_reverse_deps(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {
                "app": _skill_record("app", deps=["lib"]),
                "lib": _skill_record("lib"),
            })
            (td_path / ".cursor" / "skills" / "lib").mkdir(parents=True)

            result = runner.invoke(cli, ["uninstall", "lib", "-y"], obj={"config": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "depend on" in result.output

    def test_uninstall_with_prune(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {
                "app": _skill_record("app", deps=["lib"]),
                "lib": _skill_record("lib"),
            })
            (td_path / ".cursor" / "skills" / "app").mkdir(parents=True)
            (td_path / ".cursor" / "skills" / "lib").mkdir(parents=True)

            result = runner.invoke(cli, ["uninstall", "app", "--prune", "-y"], obj={"config": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "Pruned" in result.output

    def test_uninstall_nonexist(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {})

            result = runner.invoke(cli, ["uninstall", "nonexist", "-y"], obj={"config": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code != 0

    def test_uninstall_missing_arg(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["uninstall"], obj={"config": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
        assert result.exit_code == 2


# ─── OUTDATED ───

class TestOutdatedCmd:
    def test_outdated_has_updates(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo", "1.0.0")})

            mock_info = MagicMock()
            mock_info.get_skill.return_value = {"latest_version": "2.0.0"}

            with patch("skillhub_cli.commands.outdated_cmd.InfoClient", return_value=mock_info):
                result = runner.invoke(cli, ["outdated"], obj={"config": MagicMock(), "api_client": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "Outdated" in result.output

    def test_outdated_all_current(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo", "1.0.0")})

            mock_info = MagicMock()
            mock_info.get_skill.return_value = {"latest_version": "1.0.0"}

            with patch("skillhub_cli.commands.outdated_cmd.InfoClient", return_value=mock_info):
                result = runner.invoke(cli, ["outdated"], obj={"config": MagicMock(), "api_client": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "up to date" in result.output


# ─── CHECK ───

class TestCheckCmd:
    def test_check_has_issues(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo", deps=["missing"])})

            result = runner.invoke(cli, ["check"], obj={"config": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "Issues Found" in result.output or "issue" in result.output.lower()

    def test_check_all_ok(self, tmp_path: Path):
        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            td_path = Path(td)
            _write_registry(td_path, {"foo": _skill_record("foo")})
            (td_path / ".cursor" / "skills" / "foo").mkdir(parents=True)

            result = runner.invoke(cli, ["check"], obj={"config": MagicMock(), "token_store": MagicMock(), "auth_port": MagicMock()})
            assert result.exit_code == 0
            assert "consistent" in result.output.lower() or "No issues" in result.output
