"""Shared fixtures for CLI tests."""

from __future__ import annotations

import time

import pytest

from skillhub_cli.domain.token import TokenPair


@pytest.fixture()
def valid_token() -> TokenPair:
    now = time.time()
    return TokenPair(
        access_token=_make_jwt({"sub": "u1", "preferred_username": "alice", "email": "a@b.com", "realm_access": {"roles": ["user"]}}),
        refresh_token="refresh-abc",
        expires_at=now + 300,
        refresh_expires_at=now + 1800,
    )


@pytest.fixture()
def expired_access_token() -> TokenPair:
    now = time.time()
    return TokenPair(
        access_token=_make_jwt({"sub": "u1", "preferred_username": "alice", "email": "a@b.com", "realm_access": {"roles": ["user"]}}),
        refresh_token="refresh-abc",
        expires_at=now - 60,
        refresh_expires_at=now + 1800,
    )


@pytest.fixture()
def expired_refresh_token() -> TokenPair:
    now = time.time()
    return TokenPair(
        access_token="a.b.c",
        refresh_token="refresh-abc",
        expires_at=now - 60,
        refresh_expires_at=now - 10,
    )


def _make_jwt(payload: dict) -> str:
    """Build a fake JWT with unverified base64 payload for test decoding."""
    import base64
    import json

    hdr = base64.urlsafe_b64encode(json.dumps({"alg": "none"}).encode()).rstrip(b"=").decode()
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
    return f"{hdr}.{body}.sig"
