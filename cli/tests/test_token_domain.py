"""TC-10-01 ~ TC-10-05: TokenPair domain model tests."""

from __future__ import annotations

import time

from skillhub_cli.domain.token import TokenPair


def _token(access_offset: float = 300, refresh_offset: float = 1800) -> TokenPair:
    now = time.time()
    return TokenPair(
        access_token="a.b.c",
        refresh_token="r",
        expires_at=now + access_offset,
        refresh_expires_at=now + refresh_offset,
    )


class TestTokenPairExpiry:
    def test_access_not_expired(self) -> None:  # TC-10-01
        t = _token(access_offset=60)
        assert t.is_access_expired() is False

    def test_access_expired(self) -> None:  # TC-10-02
        t = _token(access_offset=-1)
        assert t.is_access_expired() is True

    def test_access_within_buffer(self) -> None:  # TC-10-03
        t = _token(access_offset=20)
        assert t.is_access_expired(buffer_seconds=30) is True

    def test_refresh_not_expired(self) -> None:  # TC-10-04
        t = _token(refresh_offset=1800)
        assert t.is_refresh_expired() is False

    def test_refresh_expired(self) -> None:  # TC-10-05
        t = _token(refresh_offset=-1)
        assert t.is_refresh_expired() is True
