"""Repository for User persistence (Keycloak subject mapping)."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from skillhub.auth.models import Principal
from skillhub.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_keycloak_sub(self, sub: str) -> User | None:
        stmt = select(User).where(User.keycloak_sub == sub)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def ensure_from_principal(self, principal: Principal) -> User:
        """Return existing user or create a row keyed by JWT ``sub``."""
        existing = await self.get_by_keycloak_sub(principal.sub)
        if existing is not None:
            return existing

        user = User(
            keycloak_sub=principal.sub,
            username=principal.username,
            email=principal.email,
            display_name=principal.username,
            role=principal.roles[0].value if principal.roles else "VIEWER",
        )
        self._session.add(user)
        await self._session.flush()
        return user

    async def get_id_by_keycloak_sub(self, sub: str) -> uuid.UUID | None:
        u = await self.get_by_keycloak_sub(sub)
        return u.id if u else None
