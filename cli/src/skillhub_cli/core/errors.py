"""Shared exception hierarchy for the CLI."""

from __future__ import annotations


class SkillHubCLIError(Exception):
    """Base class for all CLI-specific errors."""


class NotLoggedInError(SkillHubCLIError):
    def __init__(self) -> None:
        super().__init__("Not logged in. Run 'skillhub login' first.")


class SessionExpiredError(SkillHubCLIError):
    def __init__(self) -> None:
        super().__init__("Session expired. Please 'skillhub login' again.")


class AuthenticationError(SkillHubCLIError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"Authentication failed: {detail}")
        self.detail = detail


class ConfigError(SkillHubCLIError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"Invalid config at ~/.skillhub/config.toml: {detail}")
        self.detail = detail


class ManifestNotFoundError(SkillHubCLIError):
    def __init__(self) -> None:
        super().__init__("No skill.json found. Run 'skillhub init' first.")


class ManifestValidationError(SkillHubCLIError):
    def __init__(self, errors: list[str]) -> None:
        msg = "Invalid skill.json:\n" + "\n".join(f"  - {e}" for e in errors)
        super().__init__(msg)
        self.errors = errors


class VersionConflictError(SkillHubCLIError):
    def __init__(self, name: str, version: str) -> None:
        super().__init__(
            f"Version {version} of '{name}' already exists. "
            "Bump the version in skill.json and try again."
        )
        self.name = name
        self.version = version


class PackageNotFoundError(SkillHubCLIError):
    def __init__(self, name: str, version: str = "") -> None:
        ver = f"@{version}" if version else ""
        super().__init__(f"Package '{name}{ver}' not found in registry.")
        self.name = name
        self.version = version


class IntegrityError(SkillHubCLIError):
    def __init__(self, name: str, version: str) -> None:
        super().__init__(
            f"SHA256 mismatch for {name}@{version}. Download may be corrupted."
        )
        self.name = name
        self.version = version


class DependencyResolutionError(SkillHubCLIError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"Cannot resolve dependencies: {detail}")
        self.detail = detail
