"""Integration tests for search, info, list, deps CLI commands."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from skillhub_cli.main import cli


def _mock_search_response():
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "items": [
            {"name": "skill-a", "latest_version": "1.0.0", "description": "A skill", "download_count": 42},
            {"name": "skill-b", "latest_version": "2.0.0", "description": "B skill", "download_count": 10},
        ],
        "total": 2,
    }
    resp.raise_for_status.return_value = None
    return resp


def _mock_search_empty():
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {"items": [], "total": 0}
    resp.raise_for_status.return_value = None
    return resp


def _mock_info_response():
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "name": "my-skill", "latest_version": "1.0.0",
        "author": "author", "description": "desc", "downloads": 5,
        "dependencies": ["dep-a"],
    }
    resp.raise_for_status.return_value = None
    return resp


def _mock_404():
    resp = MagicMock()
    resp.status_code = 404
    resp.json.return_value = {}
    return resp


def _mock_versions():
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "name": "my-skill",
        "latest_version": "2.0.0",
        "versions": [
            {"version": "1.0.0", "published_at": "2026-01-01T00:00:00", "changelog": "init"},
            {"version": "2.0.0", "published_at": "2026-02-01T00:00:00", "changelog": "update"},
        ],
    }
    resp.raise_for_status.return_value = None
    return resp


class TestSearchCLI:
    def test_search_ok(self):
        runner = CliRunner()
        http = MagicMock()
        http.get.return_value = _mock_search_response()
        result = runner.invoke(cli, ["search", "test"], obj={"api_client": http})
        assert result.exit_code == 0
        assert "skill-a" in result.output
        http.get.assert_called_once_with(
            "/api/v1/skills",
            params={"q": "test", "page": 1, "size": 20, "sort": "name"},
        )

    def test_search_with_tags(self):
        runner = CliRunner()
        http = MagicMock()
        http.get.return_value = _mock_search_response()
        result = runner.invoke(cli, ["search", "test", "--tags", "ai,ml"], obj={"api_client": http})
        assert result.exit_code == 0

    def test_search_with_sort(self):
        runner = CliRunner()
        http = MagicMock()
        http.get.return_value = _mock_search_response()
        result = runner.invoke(cli, ["search", "test", "--sort", "downloads"], obj={"api_client": http})
        assert result.exit_code == 0

    def test_search_no_query(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["search"], obj={"api_client": MagicMock()})
        assert result.exit_code == 2


class TestInfoCLI:
    def test_info_ok(self):
        runner = CliRunner()
        http = MagicMock()
        http.get.return_value = _mock_info_response()
        result = runner.invoke(cli, ["info", "my-skill"], obj={"api_client": http})
        assert result.exit_code == 0
        assert "my-skill" in result.output

    def test_info_404(self):
        runner = CliRunner()
        http = MagicMock()
        http.get.return_value = _mock_404()
        result = runner.invoke(cli, ["info", "nonexist"], obj={"api_client": http})
        assert result.exit_code == 1

    def test_info_versions(self):
        runner = CliRunner()
        http = MagicMock()
        http.get.return_value = _mock_versions()
        result = runner.invoke(cli, ["info", "my-skill", "--versions"], obj={"api_client": http})
        assert result.exit_code == 0
        assert "1.0.0" in result.output


class TestListCLI:
    def test_list_with_records(self, tmp_path):
        registry_data = {
            "skill-x": {
                "name": "skill-x", "version": "1.0.0",
                "agent_type": "cursor", "installed_at": "2026-01-01",
                "dependencies": [],
            }
        }
        (tmp_path / ".installed.json").write_text(json.dumps(registry_data))
        runner = CliRunner()
        with patch("skillhub_cli.commands.list_cmd.Path") as MockPath:
            MockPath.cwd.return_value = tmp_path
            MockPath.home.return_value = tmp_path
            result = runner.invoke(cli, ["list"], obj={"api_client": MagicMock()})
        assert result.exit_code == 0
        assert "skill-x" in result.output

    def test_list_empty(self, tmp_path):
        runner = CliRunner()
        with patch("skillhub_cli.commands.list_cmd.Path") as MockPath:
            MockPath.cwd.return_value = tmp_path
            result = runner.invoke(cli, ["list"], obj={"api_client": MagicMock()})
        assert result.exit_code == 0
        assert "No skills installed" in result.output


class TestDepsCLI:
    def test_deps_tree(self, tmp_path):
        registry_data = {
            "a": {"name": "a", "version": "1.0.0", "agent_type": "cursor",
                   "installed_at": "2026-01-01", "dependencies": ["b"]},
            "b": {"name": "b", "version": "1.0.0", "agent_type": "cursor",
                   "installed_at": "2026-01-01", "dependencies": []},
        }
        (tmp_path / ".installed.json").write_text(json.dumps(registry_data))
        runner = CliRunner()
        with patch("skillhub_cli.commands.deps_cmd.Path") as MockPath:
            MockPath.cwd.return_value = tmp_path
            result = runner.invoke(cli, ["deps", "a"], obj={"api_client": MagicMock()})
        assert result.exit_code == 0
        assert "a" in result.output

    def test_deps_flat(self, tmp_path):
        registry_data = {
            "a": {"name": "a", "version": "1.0.0", "agent_type": "cursor",
                   "installed_at": "2026-01-01", "dependencies": ["b"]},
            "b": {"name": "b", "version": "1.0.0", "agent_type": "cursor",
                   "installed_at": "2026-01-01", "dependencies": []},
        }
        (tmp_path / ".installed.json").write_text(json.dumps(registry_data))
        runner = CliRunner()
        with patch("skillhub_cli.commands.deps_cmd.Path") as MockPath:
            MockPath.cwd.return_value = tmp_path
            result = runner.invoke(cli, ["deps", "a", "--flat"], obj={"api_client": MagicMock()})
        assert result.exit_code == 0

    def test_deps_reverse(self, tmp_path):
        registry_data = {
            "a": {"name": "a", "version": "1.0.0", "agent_type": "cursor",
                   "installed_at": "2026-01-01", "dependencies": ["b"]},
            "b": {"name": "b", "version": "1.0.0", "agent_type": "cursor",
                   "installed_at": "2026-01-01", "dependencies": []},
        }
        (tmp_path / ".installed.json").write_text(json.dumps(registry_data))
        runner = CliRunner()
        with patch("skillhub_cli.commands.deps_cmd.Path") as MockPath:
            MockPath.cwd.return_value = tmp_path
            result = runner.invoke(cli, ["deps", "b", "--reverse"], obj={"api_client": MagicMock()})
        assert result.exit_code == 0
        assert "a" in result.output
