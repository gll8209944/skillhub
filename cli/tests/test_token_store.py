"""TC-10-09 ~ TC-10-12: TokenStore tests."""

from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from skillhub_cli.domain.token import TokenPair
from skillhub_cli.infrastructure.token_store import TokenStore


def _sample_token() -> TokenPair:
    now = time.time()
    return TokenPair(
        access_token="acc",
        refresh_token="ref",
        expires_at=now + 300,
        refresh_expires_at=now + 1800,
    )


class TestTokenStoreKeyring:
    @patch("skillhub_cli.infrastructure.token_store.keyring", create=True)
    def test_save_load_via_keyring(self, mock_kr: MagicMock, tmp_path: Path) -> None:  # TC-10-09
        import importlib
        import skillhub_cli.infrastructure.token_store as mod

        stored: dict[str, str] = {}

        def set_pw(svc: str, acc: str, data: str) -> None:
            stored[f"{svc}/{acc}"] = data

        def get_pw(svc: str, acc: str) -> str | None:
            return stored.get(f"{svc}/{acc}")

        mock_kr.set_password = set_pw
        mock_kr.get_password = get_pw

        store = TokenStore(fallback_path=tmp_path / "creds.json")
        token = _sample_token()
        with patch.dict("sys.modules", {"keyring": mock_kr}):
            store.save(token)
            loaded = store.load()

        assert loaded is not None
        assert loaded.access_token == token.access_token


class TestTokenStoreFileFallback:
    def test_save_load_file(self, tmp_path: Path) -> None:  # TC-10-10
        creds = tmp_path / "credentials.json"
        store = TokenStore(fallback_path=creds)
        token = _sample_token()
        # Force keyring to fail by patching import
        with patch.dict("sys.modules", {"keyring": None}):
            store.save(token)

        assert creds.exists()
        raw = json.loads(creds.read_text())
        assert raw["access_token"] == "acc"

    def test_clear(self, tmp_path: Path) -> None:  # TC-10-11
        creds = tmp_path / "credentials.json"
        creds.write_text("{}")
        store = TokenStore(fallback_path=creds)
        with patch.dict("sys.modules", {"keyring": None}):
            store.clear()
        assert not creds.exists()

    def test_load_empty(self, tmp_path: Path) -> None:  # TC-10-12
        store = TokenStore(fallback_path=tmp_path / "nope.json")
        with patch.dict("sys.modules", {"keyring": None}):
            assert store.load() is None
