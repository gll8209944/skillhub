"""Token persistence — keyring with file fallback."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from skillhub_cli.domain.token import TokenPair

_FALLBACK_DIR = Path.home() / ".skillhub"
_FALLBACK_PATH = _FALLBACK_DIR / "credentials.json"
_SERVICE = "skillhub"
_ACCOUNT = "token"


class TokenStore:
    def __init__(self, fallback_path: Path | None = None) -> None:
        self._path = fallback_path or _FALLBACK_PATH

    def save(self, token: TokenPair) -> None:
        data = json.dumps(asdict(token))
        try:
            import keyring

            keyring.set_password(_SERVICE, _ACCOUNT, data)
        except Exception:
            self._save_file(data)

    def load(self) -> TokenPair | None:
        data: str | None = None
        try:
            import keyring

            data = keyring.get_password(_SERVICE, _ACCOUNT)
        except Exception:
            data = self._load_file()
        if data is None:
            data = self._load_file()
        if data is None:
            return None
        return TokenPair(**json.loads(data))

    def clear(self) -> None:
        try:
            import keyring

            keyring.delete_password(_SERVICE, _ACCOUNT)
        except Exception:
            pass
        if self._path.exists():
            self._path.unlink()

    def _save_file(self, data: str) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(data, encoding="utf-8")
        self._path.chmod(0o600)

    def _load_file(self) -> str | None:
        if not self._path.exists():
            return None
        return self._path.read_text(encoding="utf-8")
