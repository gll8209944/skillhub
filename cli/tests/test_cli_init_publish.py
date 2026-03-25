"""TC-11-IT-01~08: CLI integration tests for init and publish commands."""

import json
import os
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from skillhub_cli.main import cli


def test_init_creates_project(tmp_path):
    """TC-11-IT-01: skillhub init test-skill creates directory + files."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "test-skill"])
        assert result.exit_code == 0, result.output
        assert os.path.isdir("test-skill")
        assert os.path.isfile("test-skill/skill.json")
        assert os.path.isfile("test-skill/SKILL.md")
        assert os.path.isfile("test-skill/README.md")


def test_init_with_deps_template(tmp_path):
    """TC-11-IT-02: init --template with-deps includes dependencies."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["init", "dep-skill", "--template", "with-deps"])
        assert result.exit_code == 0, result.output
        data = json.loads(open("dep-skill/skill.json").read())
        assert "dependencies" in data
        assert "example-dep" in data["dependencies"]


def test_init_missing_name():
    """TC-11-IT-03: init without name arg exits with code 2."""
    runner = CliRunner()
    result = runner.invoke(cli, ["init"])
    assert result.exit_code == 2


def test_publish_dry_run(tmp_path):
    """TC-11-IT-04: publish --dry-run with valid skill.json exits 0."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        os.makedirs(".", exist_ok=True)
        with open("skill.json", "w") as f:
            json.dump({
                "name": "dry-test",
                "version": "1.0.0",
                "description": "test",
                "author": "alice",
            }, f)
        with open("SKILL.md", "w") as f:
            f.write("# dry-test\n")
        result = runner.invoke(cli, ["publish", "--dry-run"])
        assert result.exit_code == 0, result.output
        assert "Dry run" in result.output


def test_publish_no_skill_json(tmp_path):
    """TC-11-IT-05: publish without skill.json exits 1."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        result = runner.invoke(cli, ["publish", "--dry-run"])
        assert result.exit_code == 1
        assert "skill.json" in result.output


def test_publish_invalid_manifest(tmp_path):
    """TC-11-IT-06: publish with invalid manifest exits 1."""
    runner = CliRunner()
    with runner.isolated_filesystem(temp_dir=tmp_path):
        with open("skill.json", "w") as f:
            json.dump({"name": "INVALID", "version": "bad"}, f)
        result = runner.invoke(cli, ["publish", "--dry-run"])
        assert result.exit_code == 1
        assert "slug" in result.output or "semver" in result.output


def _make_publish_project(name: str = "ok-skill"):
    with open("skill.json", "w") as f:
        json.dump({
            "name": name,
            "version": "1.0.0",
            "description": "test",
            "author": "alice",
        }, f)
    with open("SKILL.md", "w") as f:
        f.write(f"# {name}\n")


def test_publish_mock_success(tmp_path):
    """TC-11-IT-07: publish with mocked API succeeds."""
    runner = CliRunner()
    mock_publisher = MagicMock()
    mock_publisher.create_skill.return_value = {"name": "ok-skill"}
    mock_publisher.upload_version.return_value = {"id": "v1"}

    with runner.isolated_filesystem(temp_dir=tmp_path):
        _make_publish_project("ok-skill")
        with patch(
            "skillhub_cli.commands.publish_cmd.PublishClient",
            return_value=mock_publisher,
        ), patch.object(
            cli, "invoke",
            wraps=cli.invoke,
        ):
            # Inject api_client into the Click context via obj override
            result = runner.invoke(
                cli,
                ["publish"],
                input="y\n",
                obj={"api_client": MagicMock()},
            )
            assert result.exit_code == 0, result.output
            assert "Published" in result.output


def test_publish_mock_409(tmp_path):
    """TC-11-IT-08: publish with mocked 409 exits 1."""
    from skillhub_cli.core.errors import VersionConflictError

    runner = CliRunner()
    mock_publisher = MagicMock()
    mock_publisher.create_skill.return_value = {"exists": True}
    mock_publisher.upload_version.side_effect = VersionConflictError("conflict-skill", "1.0.0")

    with runner.isolated_filesystem(temp_dir=tmp_path):
        _make_publish_project("conflict-skill")
        with patch(
            "skillhub_cli.commands.publish_cmd.PublishClient",
            return_value=mock_publisher,
        ):
            result = runner.invoke(
                cli,
                ["publish"],
                input="y\n",
                obj={"api_client": MagicMock()},
            )
            assert result.exit_code == 1
            assert "already exists" in result.output
