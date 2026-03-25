"""Tests for auth models, JWT validation, and dependency logic."""

from __future__ import annotations

import base64
import time
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from jose import jwk, jwt

from skillhub.auth.jwks_provider import JWKSProvider
from skillhub.auth.jwt_validator import JWTValidator, _extract_roles
from skillhub.auth.models import Principal, Role


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_rsa_key_pair() -> tuple[bytes, dict[str, str]]:
    """Generate an RSA key pair and return (private_pem, public_jwk_dict)."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    pub = private_key.public_key().public_numbers()

    def _b64u(val: int) -> str:
        length = (val.bit_length() + 7) // 8
        return base64.urlsafe_b64encode(val.to_bytes(length, "big")).rstrip(b"=").decode()

    jwk_dict = {
        "kty": "RSA",
        "kid": "test-key-1",
        "use": "sig",
        "alg": "RS256",
        "n": _b64u(pub.n),
        "e": _b64u(pub.e),
    }
    return private_pem, jwk_dict


# ---------------------------------------------------------------------------
# Role enum
# ---------------------------------------------------------------------------


class TestRoleEnum:
    def test_values(self) -> None:
        assert Role.VIEWER.value == "VIEWER"
        assert Role.DEVELOPER.value == "DEVELOPER"
        assert Role.TEAM_LEAD.value == "TEAM_LEAD"
        assert Role.ADMIN.value == "ADMIN"

    def test_is_str(self) -> None:
        assert isinstance(Role.VIEWER, str)
        assert Role.VIEWER == "VIEWER"

    def test_from_string(self) -> None:
        assert Role("VIEWER") is Role.VIEWER

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError):
            Role("NONEXISTENT")


# ---------------------------------------------------------------------------
# Principal.has_role
# ---------------------------------------------------------------------------


class TestPrincipalHasRole:
    def test_has_exact_role(self) -> None:
        p = Principal(sub="u1", username="alice", roles=[Role.DEVELOPER])
        assert p.has_role(Role.DEVELOPER) is True
        assert p.has_role(Role.ADMIN) is False

    def test_admin_has_all_roles(self) -> None:
        p = Principal(sub="u2", username="bob", roles=[Role.ADMIN])
        assert p.has_role(Role.VIEWER) is True
        assert p.has_role(Role.DEVELOPER) is True
        assert p.has_role(Role.TEAM_LEAD) is True
        assert p.has_role(Role.ADMIN) is True

    def test_no_roles(self) -> None:
        p = Principal(sub="u3", username="carol")
        assert p.has_role(Role.VIEWER) is False

    def test_multiple_roles(self) -> None:
        p = Principal(sub="u4", username="dave", roles=[Role.VIEWER, Role.DEVELOPER])
        assert p.has_role(Role.VIEWER) is True
        assert p.has_role(Role.DEVELOPER) is True
        assert p.has_role(Role.TEAM_LEAD) is False

    def test_optional_email(self) -> None:
        p = Principal(sub="u5", username="fay", email="fay@example.com")
        assert p.email == "fay@example.com"

    def test_default_empty_roles(self) -> None:
        p = Principal(sub="u6", username="gus")
        assert p.roles == []


# ---------------------------------------------------------------------------
# _extract_roles helper
# ---------------------------------------------------------------------------


class TestExtractRoles:
    def test_from_resource_access(self) -> None:
        payload = {
            "resource_access": {"skillhub-api": {"roles": ["DEVELOPER", "VIEWER"]}},
            "realm_access": {"roles": []},
        }
        roles = _extract_roles(payload, "skillhub-api")
        assert Role.DEVELOPER in roles
        assert Role.VIEWER in roles

    def test_from_realm_access(self) -> None:
        payload = {
            "resource_access": {},
            "realm_access": {"roles": ["ADMIN"]},
        }
        roles = _extract_roles(payload, "skillhub-api")
        assert Role.ADMIN in roles

    def test_unknown_roles_skipped(self) -> None:
        payload = {
            "resource_access": {},
            "realm_access": {"roles": ["UNKNOWN_ROLE", "VIEWER"]},
        }
        roles = _extract_roles(payload, "skillhub-api")
        assert len(roles) == 1
        assert Role.VIEWER in roles

    def test_empty_payload(self) -> None:
        assert _extract_roles({}, "skillhub-api") == []


# ---------------------------------------------------------------------------
# JWKSProvider
# ---------------------------------------------------------------------------


class TestJWKSProvider:
    @pytest.mark.anyio
    async def test_refresh_and_get_key(self) -> None:
        _, public_jwk = _make_rsa_key_pair()
        jwks_response = {"keys": [public_jwk]}

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = jwks_response
        mock_response.raise_for_status = MagicMock()

        provider = JWKSProvider("http://localhost:28080", "skillhub")

        with patch("skillhub.auth.jwks_provider.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_cls.return_value = mock_client

            key = await provider.get_signing_key("test-key-1")
            assert key is not None

    @pytest.mark.anyio
    async def test_missing_kid_raises(self) -> None:
        _, public_jwk = _make_rsa_key_pair()
        jwks_response = {"keys": [public_jwk]}

        mock_response = MagicMock()
        mock_response.json.return_value = jwks_response
        mock_response.raise_for_status = MagicMock()

        provider = JWKSProvider("http://localhost:28080", "skillhub")

        with patch("skillhub.auth.jwks_provider.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_cls.return_value = mock_client

            with pytest.raises(ValueError, match="not found"):
                await provider.get_signing_key("nonexistent-kid")

    @pytest.mark.anyio
    async def test_cache_ttl(self) -> None:
        _, public_jwk = _make_rsa_key_pair()
        jwks_response = {"keys": [public_jwk]}

        mock_response = MagicMock()
        mock_response.json.return_value = jwks_response
        mock_response.raise_for_status = MagicMock()

        provider = JWKSProvider("http://localhost:28080", "skillhub", cache_ttl=1)

        with patch("skillhub.auth.jwks_provider.httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_cls.return_value = mock_client

            await provider.get_signing_key("test-key-1")
            first_call_count = mock_client.get.call_count

            await provider.get_signing_key("test-key-1")
            assert mock_client.get.call_count == first_call_count

            provider._last_refresh = time.monotonic() - 2
            await provider.get_signing_key("test-key-1")
            assert mock_client.get.call_count == first_call_count + 1


# ---------------------------------------------------------------------------
# JWTValidator
# ---------------------------------------------------------------------------


class TestJWTValidator:
    @pytest.fixture()
    def rsa_keys(self) -> tuple[bytes, dict[str, str]]:
        return _make_rsa_key_pair()

    @pytest.fixture()
    def provider(self, rsa_keys: tuple[bytes, dict[str, str]]) -> JWKSProvider:
        _, jwk_dict = rsa_keys
        p = JWKSProvider("http://localhost:28080", "skillhub")
        p._keys = {"test-key-1": jwk.construct(jwk_dict)}
        p._last_refresh = time.monotonic()
        return p

    @pytest.mark.anyio
    async def test_validate_good_token(self, rsa_keys: tuple, provider: JWKSProvider) -> None:
        private_pem, _ = rsa_keys
        payload = {
            "sub": "user-123",
            "preferred_username": "alice",
            "email": "alice@example.com",
            "aud": "skillhub-api",
            "exp": int(time.time()) + 300,
            "iat": int(time.time()),
            "resource_access": {"skillhub-api": {"roles": ["DEVELOPER"]}},
        }
        token = jwt.encode(payload, private_pem, algorithm="RS256", headers={"kid": "test-key-1"})

        validator = JWTValidator(provider, audience="skillhub-api")
        principal = await validator.validate(token)

        assert principal.sub == "user-123"
        assert principal.username == "alice"
        assert principal.email == "alice@example.com"
        assert Role.DEVELOPER in principal.roles

    @pytest.mark.anyio
    async def test_validate_expired_token_raises(self, rsa_keys: tuple, provider: JWKSProvider) -> None:
        private_pem, _ = rsa_keys
        payload = {
            "sub": "user-123",
            "preferred_username": "alice",
            "aud": "skillhub-api",
            "exp": int(time.time()) - 60,
            "iat": int(time.time()) - 120,
        }
        token = jwt.encode(payload, private_pem, algorithm="RS256", headers={"kid": "test-key-1"})

        validator = JWTValidator(provider, audience="skillhub-api")
        with pytest.raises(Exception):
            await validator.validate(token)

    @pytest.mark.anyio
    async def test_validate_wrong_audience_raises(self, rsa_keys: tuple, provider: JWKSProvider) -> None:
        private_pem, _ = rsa_keys
        payload = {
            "sub": "user-123",
            "preferred_username": "alice",
            "aud": "wrong-audience",
            "exp": int(time.time()) + 300,
            "iat": int(time.time()),
        }
        token = jwt.encode(payload, private_pem, algorithm="RS256", headers={"kid": "test-key-1"})

        validator = JWTValidator(provider, audience="skillhub-api")
        with pytest.raises(Exception):
            await validator.validate(token)

    @pytest.mark.anyio
    async def test_validate_missing_kid_raises(self) -> None:
        payload = {"sub": "u1"}
        token = jwt.encode(payload, "secret", algorithm="HS256")

        provider = JWKSProvider("http://localhost:28080", "skillhub")
        validator = JWTValidator(provider, audience="skillhub-api")

        with pytest.raises(Exception):
            await validator.validate(token)


# ---------------------------------------------------------------------------
# require_role dependency
# ---------------------------------------------------------------------------


class TestRequireRole:
    @pytest.mark.anyio
    async def test_require_role_passes(self) -> None:
        from skillhub.auth.dependencies import require_role

        dep = require_role(Role.DEVELOPER)
        user = Principal(sub="u1", username="alice", roles=[Role.DEVELOPER])
        result = await dep(user=user)
        assert result.sub == "u1"

    @pytest.mark.anyio
    async def test_require_role_admin_passes(self) -> None:
        from skillhub.auth.dependencies import require_role

        dep = require_role(Role.TEAM_LEAD)
        user = Principal(sub="u2", username="bob", roles=[Role.ADMIN])
        result = await dep(user=user)
        assert result.sub == "u2"

    @pytest.mark.anyio
    async def test_require_role_forbidden(self) -> None:
        from fastapi import HTTPException

        from skillhub.auth.dependencies import require_role

        dep = require_role(Role.ADMIN)
        user = Principal(sub="u3", username="carol", roles=[Role.VIEWER])

        with pytest.raises(HTTPException) as exc_info:
            await dep(user=user)
        assert exc_info.value.status_code == 403


# ---------------------------------------------------------------------------
# get_current_user dependency
# ---------------------------------------------------------------------------


class TestGetCurrentUser:
    @pytest.mark.anyio
    async def test_raises_401_when_none(self) -> None:
        from fastapi import HTTPException

        from skillhub.auth.dependencies import get_current_user

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(user=None)
        assert exc_info.value.status_code == 401

    @pytest.mark.anyio
    async def test_returns_user_when_present(self) -> None:
        from skillhub.auth.dependencies import get_current_user

        user = Principal(sub="u1", username="alice", roles=[Role.VIEWER])
        result = await get_current_user(user=user)
        assert result is user
