"""Unit tests for StorageAdapter (UT-STOR-001 ~ UT-STOR-002)."""

from unittest.mock import MagicMock

from skillhub.core.storage import StorageAdapter


def _make_adapter() -> tuple[StorageAdapter, MagicMock]:
    mock_client = MagicMock()
    adapter = StorageAdapter(mock_client, "test-bucket")
    return adapter, mock_client


def test_upload_s3_key_format() -> None:
    """UT-STOR-001: S3 key follows skills/{name}/{ver}/{name}-{ver}.tar.gz"""
    adapter, mock_client = _make_adapter()
    s3_key, _sha, _size = adapter.upload_skill_package("my-skill", "1.2.3", b"data")
    assert s3_key == "skills/my-skill/1.2.3/my-skill-1.2.3.tar.gz"
    mock_client.put_object.assert_called_once()


def test_upload_returns_correct_tuple() -> None:
    """UT-STOR-002: returns (s3_key, sha256, file_size)"""
    adapter, _ = _make_adapter()
    data = b"some package content"
    s3_key, sha256, file_size = adapter.upload_skill_package("x", "0.1.0", data)
    assert s3_key == "skills/x/0.1.0/x-0.1.0.tar.gz"
    assert len(sha256) == 64
    assert file_size == len(data)
