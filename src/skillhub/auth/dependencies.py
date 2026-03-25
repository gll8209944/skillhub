"""FastAPI dependencies for JWT authentication and RBAC."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any

import structlog
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from skillhub.auth.jwt_validator import JWTValidator
from skillhub.auth.jwks_provider import JWKSProvider
from skillhub.auth.models import Principal, Role
from skillhub.config import settings

logger = structlog.get_logger()

_DOWNLOAD_ROLES: frozenset[Role] = frozenset(
    {Role.DEVELOPER, Role.TEAM_LEAD, Role.ADMIN},
)

_bearer = HTTPBearer(auto_error=False)

_jwks_provider: JWKSProvider | None = None
_jwt_validator: JWTValidator | None = None


def _get_validator() -> JWTValidator:
    global _jwks_provider, _jwt_validator  # noqa: PLW0603
    if _jwt_validator is None:
        _jwks_provider = JWKSProvider(
            keycloak_url=settings.keycloak_url,
            realm=settings.keycloak_realm,
        )
        _jwt_validator = JWTValidator(
            jwks_provider=_jwks_provider,
            audience=settings.keycloak_client_id,
            algorithm=settings.jwt_algorithm,
        )
    return _jwt_validator


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> Principal | None:
    """Return authenticated Principal or None if no/invalid token.

    In MVP dev mode, returns None (unauthenticated) when Keycloak is
    unreachable rather than rejecting the request outright.
    """
    if credentials is None:
        return None

    validator = _get_validator()
    try:
        return await validator.validate(credentials.credentials)
    except Exception as exc:
        logger.warning("jwt_validation_failed", error=str(exc))
        return None


async def get_current_user(
    user: Principal | None = Depends(get_current_user_optional),
) -> Principal:
    """Require an authenticated user. Raises 401 if absent."""
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def require_download_principal(
    user: Principal | None = Depends(get_current_user_optional),
) -> Principal:
    """Allow package download for DEVELOPER, TEAM_LEAD, or ADMIN (VIEWER and anon denied)."""
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if Role.ADMIN in user.roles or bool(set(user.roles) & _DOWNLOAD_ROLES):
        return user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Role 'DEVELOPER' or higher required for download",
    )


def require_role(role: Role) -> Callable[..., Coroutine[Any, Any, Principal]]:
    """Factory that returns a dependency checking the user has *role*."""

    async def _check(user: Principal = Depends(get_current_user)) -> Principal:
        if not user.has_role(role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role.value}' required",
            )
        return user

    return _check
