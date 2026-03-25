"""Auth domain models: roles and authenticated principal."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


class Role(str, Enum):
    VIEWER = "VIEWER"
    DEVELOPER = "DEVELOPER"
    TEAM_LEAD = "TEAM_LEAD"
    ADMIN = "ADMIN"


class Principal(BaseModel):
    sub: str
    username: str
    email: str | None = None
    roles: list[Role] = []

    def has_role(self, role: Role) -> bool:
        return Role.ADMIN in self.roles or role in self.roles
