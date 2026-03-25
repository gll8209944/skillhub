"""TC-12-IT-01 ~ TC-12-IT-08: CLI install integration tests."""

from __future__ import annotations

import hashlib
import io
import tarfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from skillhub_cli.main import cli


def _make_tarball() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        data = b"# hello"
        info = tarfile.TarInfo(name="SKILL.md")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _mock_resolve_response(name: str, version: str = "1.0.0"):
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "install_order": [{"name": name, "version": version, "sha256": ""}],
        "total": 1,
    }
    resp.raise_for_status = MagicMock()
    return resp


def _mock_skill_response(name: str, version: str = "1.0.0"):
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {"name": name, "latest_version": version}
    resp.raise_for_status = MagicMock()
    return resp


def _mock_download_response(data: bytes):
    sha = hashlib.sha256(data).hexdigest()
    resp = MagicMock()
    resp.status_code = 200
    resp.content = data
    resp.headers = {"x-sha256": sha}
    resp.raise_for_status = MagicMock()
    return resp


def _mock_404():
    resp = MagicMock()
    resp.status_code = 404
    resp.raise_for_status = MagicMock(side_effect=Exception("404"))
    return resp


class TestCliInstall:
    def test_install_skip_deps(self, tmp_path: Path) -> None:
        tarball = _make_tarball()
        api = MagicMock()
        api.get.side_effect = [
            _mock_skill_response("test-skill", "1.0.0"),
            _mock_download_response(tarball),
        ]
        (tmp_path / ".cursor").mkdir()

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            Path(td, ".cursor").mkdir(exist_ok=True)
            result = runner.invoke(
                cli,
                ["install", "test-skill", "--skip-deps"],
                obj={"api_client": api, "config": MagicMock()},
            )
            assert result.exit_code == 0, result.output
            assert "Installed 1" in result.output

    def test_install_with_version_cursor(self, tmp_path: Path) -> None:
        tarball = _make_tarball()
        api = MagicMock()
        api.get.return_value = _mock_download_response(tarball)
        api.post.return_value = _mock_resolve_response("test-skill", "1.0.0")

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            Path(td, ".cursor").mkdir(exist_ok=True)
            result = runner.invoke(
                cli,
                ["install", "test-skill@1.0.0", "--agent", "cursor"],
                obj={"api_client": api, "config": MagicMock()},
            )
            assert result.exit_code == 0, result.output

    def test_install_claude_code(self, tmp_path: Path) -> None:
        tarball = _make_tarball()
        api = MagicMock()
        api.get.side_effect = [
            _mock_skill_response("test-skill", "1.0.0"),
            _mock_download_response(tarball),
        ]
        api.post.return_value = _mock_resolve_response("test-skill")

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            Path(td, ".claude").mkdir(exist_ok=True)
            result = runner.invoke(
                cli,
                ["install", "test-skill", "--agent", "claude-code"],
                obj={"api_client": api, "config": MagicMock()},
            )
            assert result.exit_code == 0, result.output
            assert Path(td, ".claude", "plugins", "test-skill", "SKILL.md").exists()

    def test_install_404(self, tmp_path: Path) -> None:
        api = MagicMock()
        api.get.return_value = _mock_404()

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            Path(td, ".cursor").mkdir(exist_ok=True)
            result = runner.invoke(
                cli,
                ["install", "nonexist"],
                obj={"api_client": api, "config": MagicMock()},
            )
            assert result.exit_code != 0

    def test_install_integrity_fail(self, tmp_path: Path) -> None:
        tarball = _make_tarball()
        api = MagicMock()
        api.post.return_value = _mock_resolve_response("corrupt-skill")
        bad_resp = MagicMock()
        bad_resp.status_code = 200
        bad_resp.content = tarball
        bad_resp.headers = {"x-sha256": "wrong-hash"}
        bad_resp.raise_for_status = MagicMock()
        api.get.side_effect = [
            _mock_skill_response("corrupt-skill", "1.0.0"),
            bad_resp,
        ]

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            Path(td, ".cursor").mkdir(exist_ok=True)
            result = runner.invoke(
                cli,
                ["install", "corrupt-skill"],
                obj={"api_client": api, "config": MagicMock()},
            )
            assert result.exit_code != 0

    def test_install_with_deps(self, tmp_path: Path) -> None:
        tarball = _make_tarball()
        api = MagicMock()
        resolve_resp = MagicMock()
        resolve_resp.status_code = 200
        resolve_resp.json.return_value = {
            "install_order": [
                {"name": "dep-a", "version": "0.1.0", "sha256": ""},
                {"name": "with-deps", "version": "1.0.0", "sha256": ""},
            ],
            "total": 2,
        }
        resolve_resp.raise_for_status = MagicMock()
        api.post.return_value = resolve_resp
        api.get.side_effect = [
            _mock_skill_response("with-deps", "1.0.0"),
            _mock_download_response(tarball),
            _mock_download_response(tarball),
        ]

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            Path(td, ".cursor").mkdir(exist_ok=True)
            result = runner.invoke(
                cli,
                ["install", "with-deps"],
                obj={"api_client": api, "config": MagicMock()},
            )
            assert result.exit_code == 0, result.output
            assert "Installed 2" in result.output

    def test_install_already_exists_overwrite(self, tmp_path: Path) -> None:
        tarball = _make_tarball()
        api = MagicMock()
        api.get.side_effect = [
            _mock_skill_response("already-exists", "1.0.0"),
            _mock_download_response(tarball),
        ]

        runner = CliRunner()
        with runner.isolated_filesystem(temp_dir=tmp_path) as td:
            Path(td, ".cursor").mkdir(exist_ok=True)
            result = runner.invoke(
                cli,
                ["install", "already-exists", "--skip-deps", "-y"],
                obj={"api_client": api, "config": MagicMock()},
            )
            assert result.exit_code == 0, result.output

    def test_install_no_arg(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["install"], obj={"config": MagicMock()})
        assert result.exit_code == 2
