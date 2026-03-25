"""SkillDependency ORM model — inter-skill dependency declarations."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from skillhub.models.base import Base


class SkillDependency(Base):
    __tablename__ = "skill_dependencies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("skill_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dependency_skill_name: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    version_constraint: Mapped[str] = mapped_column(String(64), nullable=False)
    is_optional: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    resolved_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skill_versions.id", ondelete="SET NULL"), nullable=True
    )

    skill_version: Mapped[SkillVersion] = relationship(
        "SkillVersion", back_populates="dependencies", foreign_keys=[skill_version_id]
    )


from skillhub.models.skill import SkillVersion  # noqa: E402, TC001
