"""TC-11-17~18: UseCase tests for init and publish."""

import json
from pathlib import Path
from unittest.mock import MagicMock

from skillhub_cli.application.init_usecase import InitUseCase
from skillhub_cli.application.publish_usecase import PublishUseCase
from skillhub_cli.infrastructure.packager import Packager


def test_init_usecase_basic(tmp_path):
    """TC-11-17: InitUseCase creates 3 files with valid skill.json."""
    target = tmp_path / "new-skill"
    result = InitUseCase().execute("new-skill", "basic", target)
    assert result == target
    assert (target / "skill.json").exists()
    assert (target / "SKILL.md").exists()
    assert (target / "README.md").exists()
    data = json.loads((target / "skill.json").read_text())
    assert data["name"] == "new-skill"
    assert data["version"] == "0.1.0"


def test_publish_usecase_full_flow(tmp_path):
    """TC-11-18: PublishUseCase validate→package→publish chain."""
    proj = tmp_path / "pub-test"
    proj.mkdir()
    (proj / "skill.json").write_text(json.dumps({
        "name": "pub-test",
        "version": "1.0.0",
        "description": "test",
        "author": "alice",
    }))
    (proj / "SKILL.md").write_text("# pub-test\n")

    mock_publisher = MagicMock()
    mock_publisher.create_skill.return_value = {"name": "pub-test"}
    mock_publisher.upload_version.return_value = {"id": "v1"}

    uc = PublishUseCase(Packager(), mock_publisher)
    manifest, result = uc.validate(proj)
    assert result.valid
    bundle = uc.package(proj)
    assert bundle.file_count == 2
    uc.publish(manifest, bundle)
    mock_publisher.create_skill.assert_called_once()
    mock_publisher.upload_version.assert_called_once()
