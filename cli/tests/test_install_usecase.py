"""TC-12-16 ~ TC-12-18: InstallUseCase unit tests."""

from __future__ import annotations

import hashlib
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from skillhub_cli.application.install_usecase import InstallUseCase
from skillhub_cli.core.errors import IntegrityError
from skillhub_cli.domain.install import InstallPlan, ResolvedPackage


def _tarball_bytes() -> bytes:
    import io, tarfile
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        data = b"# test"
        info = tarfile.TarInfo(name="SKILL.md")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _setup(tmp_path: Path, plan: InstallPlan | None = None):
    resolver = MagicMock()
    fetcher = MagicMock()
    from skillhub_cli.infrastructure.agent_layout import AgentLayoutAdapter
    from skillhub_cli.infrastructure.install_registry import InstallRegistry

    layout = AgentLayoutAdapter()
    registry = InstallRegistry()

    tarball = _tarball_bytes()
    fetcher.download_verified.return_value = tarball

    if plan is None:
        plan = InstallPlan(
            target=ResolvedPackage("my-skill", "1.0.0", hashlib.sha256(tarball).hexdigest()),
            dependencies=[ResolvedPackage("dep-a", "0.1.0", "")],
        )
    resolver.resolve.return_value = plan

    uc = InstallUseCase(resolver, fetcher, layout, registry)
    return uc, resolver, fetcher, registry


def test_full_flow(tmp_path: Path) -> None:
    (tmp_path / ".cursor").mkdir()
    uc, resolver, fetcher, registry = _setup(tmp_path)

    result = uc.execute("my-skill", "1.0.0", "cursor", False, tmp_path)
    assert result == ["dep-a", "my-skill"]
    assert fetcher.download_verified.call_count == 2
    assert registry.is_installed(tmp_path, "my-skill")
    assert registry.is_installed(tmp_path, "dep-a")


def test_skip_deps(tmp_path: Path) -> None:
    (tmp_path / ".cursor").mkdir()
    uc, resolver, fetcher, _ = _setup(tmp_path)

    result = uc.execute("my-skill", "1.0.0", "cursor", True, tmp_path)
    assert result == ["my-skill"]
    resolver.resolve.assert_not_called()


def test_integrity_error(tmp_path: Path) -> None:
    (tmp_path / ".cursor").mkdir()
    uc, resolver, fetcher, _ = _setup(tmp_path)
    fetcher.download_verified.side_effect = IntegrityError("my-skill", "1.0.0")

    with pytest.raises(IntegrityError):
        uc.execute("my-skill", "1.0.0", "cursor", False, tmp_path)
