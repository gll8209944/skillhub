"""Business exceptions mapped to HTTP error codes."""

from __future__ import annotations


class SkillNotFoundError(Exception):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"Skill '{name}' not found")


class SkillAlreadyExistsError(Exception):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"Skill '{name}' already exists")


class VersionConflictError(Exception):
    def __init__(self, name: str, version: str) -> None:
        self.name = name
        self.version = version
        super().__init__(f"Version '{version}' already exists for skill '{name}'")


class InvalidPackageError(Exception):
    pass


class StorageError(Exception):
    pass
