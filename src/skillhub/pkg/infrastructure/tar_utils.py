"""Utilities for packing / unpacking Skill tar.gz archives.

A Skill package is a gzip-compressed tar archive containing:
  - skill.json   (manifest, validated by schema.py)
  - SKILL.md     (entry point)
  - **/*         (any supporting files)

SHA-256 checksum is computed on the final .tar.gz for integrity verification.
"""

from __future__ import annotations

import hashlib
import io
import tarfile
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


def compute_sha256(data: bytes) -> str:
    """Return hex-encoded SHA-256 digest of *data*."""
    return hashlib.sha256(data).hexdigest()


def pack_skill(source_dir: Path) -> tuple[bytes, str]:
    """Create a tar.gz archive from *source_dir*.

    Returns
    -------
    tuple[bytes, str]
        (archive_bytes, sha256_hex)
    """
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(str(source_dir), arcname=".")
    archive = buf.getvalue()
    return archive, compute_sha256(archive)


def unpack_skill(archive: bytes, dest_dir: Path) -> None:
    """Extract a tar.gz Skill archive into *dest_dir*."""
    buf = io.BytesIO(archive)
    with tarfile.open(fileobj=buf, mode="r:gz") as tar:
        tar.extractall(path=str(dest_dir), filter="data")
