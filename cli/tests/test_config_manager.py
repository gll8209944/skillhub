"""TC-10-06 ~ TC-10-08: ConfigManager tests."""

from __future__ import annotations

from pathlib import Path

from skillhub_cli.domain.config import CliConfig
from skillhub_cli.infrastructure.config_manager import ConfigManager


class TestConfigManager:
    def test_first_load_creates_default(self, tmp_path: Path) -> None:  # TC-10-06
        cfg_path = tmp_path / "config.toml"
        mgr = ConfigManager(path=cfg_path)
        config = mgr.load()
        assert config.registry_url == "http://127.0.0.1:8000"
        assert config.keycloak_url == "http://127.0.0.1:28080"
        assert config.default_agent == "cursor"
        assert cfg_path.exists()

    def test_load_existing(self, tmp_path: Path) -> None:  # TC-10-07
        cfg_path = tmp_path / "config.toml"
        cfg_path.write_text(
            '[registry]\nurl = "http://hub.example.com"\n\n[defaults]\nagent = "claude-code"\n\n[auth]\nkeycloak_url = "http://kc:8080"\n'
        )
        config = ConfigManager(path=cfg_path).load()
        assert config.registry_url == "http://hub.example.com"
        assert config.default_agent == "claude-code"
        assert config.keycloak_url == "http://kc:8080"

    def test_save(self, tmp_path: Path) -> None:  # TC-10-08
        cfg_path = tmp_path / "config.toml"
        mgr = ConfigManager(path=cfg_path)
        mgr.save(CliConfig(registry_url="http://custom:9000", default_agent="cursor"))
        text = cfg_path.read_text()
        assert "http://custom:9000" in text
        assert 'agent = "cursor"' in text
