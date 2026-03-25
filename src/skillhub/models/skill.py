"""Skill and SkillVersion ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime  # noqa: TC003

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from skillhub.models.base import Base, TimestampMixin


class Skill(TimestampMixin, Base):
    __tablename__ = "skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    namespace: Mapped[str] = mapped_column(String(128), nullable=False, default="default")
    display_name: Mapped[str] = mapped_column(String(256), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="general", index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    latest_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    author_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    download_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    search_vector = Column(TSVECTOR, nullable=True)

    versions: Mapped[list[SkillVersion]] = relationship(
        "SkillVersion", back_populates="skill", cascade="all, delete-orphan"
    )
    tags: Mapped[list[Tag]] = relationship(
        "Tag", secondary="skill_tags", back_populates="skills", lazy="selectin"
    )

    __table_args__ = (
        Index("ix_skills_search_vector", "search_vector", postgresql_using="gin"),
    )


class SkillVersion(TimestampMixin, Base):
    __tablename__ = "skill_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    changelog: Mapped[str] = mapped_column(Text, nullable=False, default="")
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    skill_meta = Column(JSONB, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    skill: Mapped[Skill] = relationship("Skill", back_populates="versions")
    dependencies: Mapped[list[SkillDependency]] = relationship(
        "SkillDependency",
        back_populates="skill_version",
        cascade="all, delete-orphan",
        foreign_keys="[SkillDependency.skill_version_id]",
    )

    __table_args__ = (
        Index("ix_skill_versions_skill_version", "skill_id", "version", unique=True),
    )


from skillhub.models.dependency import SkillDependency  # noqa: E402, TC001
from skillhub.models.tag import Tag  # noqa: E402, TC001
