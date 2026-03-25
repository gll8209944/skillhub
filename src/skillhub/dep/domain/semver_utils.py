"""Semantic versioning constraint matching (semver + ^ ~ >= < = *)."""

from __future__ import annotations

import re

import semver


def parse_version(version_str: str) -> semver.Version:
    """Parse a semver string, raising ValueError on failure."""
    return semver.Version.parse(version_str)


def satisfies(version_str: str, constraint: str) -> bool:
    """Whether *version_str* satisfies *constraint* (comma-separated parts are ANDed)."""
    ver = parse_version(version_str)
    parts = [p for p in re.split(r"\s*,\s*", constraint.strip()) if p]
    if not parts:
        return True
    return all(_check_single(ver, part) for part in parts)


def _check_single(ver: semver.Version, expr: str) -> bool:
    e = expr.strip()
    if e in ("*", "x", "X"):
        return True
    # e.g. 1.* or 1.x — same major, any minor/patch
    m = re.fullmatch(r"(\d+)\.(?:\*|x|X)", e, flags=re.IGNORECASE)
    if m:
        major = int(m.group(1))
        return ver.major == major
    if e.startswith("^"):
        return _caret_match(ver, e[1:])
    if e.startswith("~"):
        return _tilde_match(ver, e[1:])
    if e.startswith(">="):
        return ver >= parse_version(e[2:])
    if e.startswith("<="):
        return ver <= parse_version(e[2:])
    if e.startswith(">"):
        return ver > parse_version(e[1:])
    if e.startswith("<"):
        return ver < parse_version(e[1:])
    if e.startswith("==") or e.startswith("="):
        raw = e.lstrip("=")
        if raw in ("*", "x", "X"):
            return True
        return ver == parse_version(raw)
    return ver == parse_version(e)


def _caret_match(ver: semver.Version, base_str: str) -> bool:
    """Caret (^) — compatible with version, allows patch & minor bumps."""
    base = parse_version(base_str)
    if base.major != 0:
        return ver >= base and ver.major == base.major
    if base.minor != 0:
        return ver >= base and ver.major == base.major and ver.minor == base.minor
    return ver == base


def _tilde_match(ver: semver.Version, base_str: str) -> bool:
    """Tilde (~) — allows patch-level changes only."""
    base = parse_version(base_str)
    return ver >= base and ver.major == base.major and ver.minor == base.minor
