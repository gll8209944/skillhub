"""TC-12-07 ~ TC-12-10: ArtifactFetcher unit tests."""

from __future__ import annotations

import hashlib
from unittest.mock import MagicMock

import pytest

from skillhub_cli.core.errors import PackageNotFoundError
from skillhub_cli.infrastructure.artifact_fetcher import ArtifactFetcher


def _make_response(status: int, content: bytes = b"", headers: dict | None = None, json_data: dict | None = None):
    resp = MagicMock()
    resp.status_code = status
    resp.content = content
    resp.headers = headers or {}
    resp.json.return_value = json_data or {}
    resp.raise_for_status = MagicMock()
    if status >= 400:
        resp.raise_for_status.side_effect = Exception(f"HTTP {status}")
    return resp


def test_download_success() -> None:
    data = b"tarball-content"
    sha = hashlib.sha256(data).hexdigest()
    client = MagicMock()
    client.get.return_value = _make_response(200, data, {"x-sha256": sha})

    fetcher = ArtifactFetcher(client)
    result_data, result_sha = fetcher.download("test-skill", "1.0.0")
    assert result_data == data
    assert result_sha == sha


def test_download_via_presigned_url() -> None:
    data = b"tarball-content"
    sha = hashlib.sha256(data).hexdigest()
    client = MagicMock()
    client.get.side_effect = [
        _make_response(
            200,
            b"",
            {"content-type": "application/json"},
            {"download_url": "http://localhost:29000/file.tar.gz"},
        ),
        _make_response(
            200,
            b"",
            {"content-type": "application/json"},
            {"checksum_sha256": sha},
        ),
        _make_response(200, data, {}),
    ]

    fetcher = ArtifactFetcher(client)
    result_data, result_sha = fetcher.download("test-skill", "1.0.0")

    assert result_data == data
    assert result_sha == sha
    assert client.get.call_args_list[2].args[0] == "http://localhost:29000/file.tar.gz"


def test_download_404() -> None:
    client = MagicMock()
    client.get.return_value = _make_response(404)

    fetcher = ArtifactFetcher(client)
    with pytest.raises(PackageNotFoundError):
        fetcher.download("nonexist", "1.0.0")


def test_verify_match() -> None:
    data = b"hello"
    sha = hashlib.sha256(data).hexdigest()
    assert ArtifactFetcher.verify(data, sha) is True


def test_verify_mismatch() -> None:
    assert ArtifactFetcher.verify(b"hello", "wrong") is False
