"""ORM model registry — import all models so Alembic autogenerate discovers them."""

from skillhub.models.base import Base, TimestampMixin
from skillhub.models.dependency import SkillDependency
from skillhub.models.download import DownloadLog
from skillhub.models.skill import Skill, SkillVersion
from skillhub.models.tag import Tag, skill_tags
from skillhub.models.user import User

__all__ = [
    "Base",
    "TimestampMixin",
    "Skill",
    "SkillVersion",
    "SkillDependency",
    "DownloadLog",
    "Tag",
    "skill_tags",
    "User",
]
