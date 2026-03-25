"""TC-12-11 ~ TC-12-12: ResolveClient unit tests."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from skillhub_cli.core.errors import DependencyResolutionError
from skillhub_cli.infrastructure.resolve_client import ResolveClient


def _mock_response(status: int, json_data: dict | None = None, text: str = ""):
    resp = MagicMock()
    resp.status_code = status
    resp.text = text
    if json_data is not None:
        resp.json.return_value = json_data
    resp.raise_for_status = MagicMock()
    if status >= 400:
        resp.raise_for_status.side_effect = Exception(f"HTTP {status}")
    return resp


def test_resolve_success() -> None:
    json_data = {
        "install_order": [
            {"name": "dep-a", "version": "0.1.0", "sha256": "aaa"},
            {"name": "my-skill", "version": "1.0.0", "sha256": "bbb"},
        ],
        "total": 2,
    }
    client = MagicMock()
    client.post.return_value = _mock_response(200, json_data)

    rc = ResolveClient(client)
    plan = rc.resolve("my-skill", "1.0.0")
    assert plan.target.name == "my-skill"
    assert plan.target.version == "1.0.0"
    assert len(plan.dependencies) == 1
    assert plan.dependencies[0].name == "dep-a"
    client.post.assert_called_once_with(
        "/api/v1/resolve",
        json={"skill": "my-skill", "version": "1.0.0"},
    )


def test_resolve_422() -> None:
    client = MagicMock()
    client.post.return_value = _mock_response(422, {"detail": "cycle detected"})

    rc = ResolveClient(client)
    with pytest.raises(DependencyResolutionError, match="cycle detected"):
        rc.resolve("bad-skill")


def test_resolve_without_version_uses_latest() -> None:
    client = MagicMock()
    client.get.return_value = _mock_response(
        200,
        {"name": "my-skill", "latest_version": "2.0.0"},
    )
    client.post.return_value = _mock_response(
        200,
        {
            "install_order": [{"name": "my-skill", "version": "2.0.0"}],
            "total": 1,
        },
    )

    rc = ResolveClient(client)
    plan = rc.resolve("my-skill")

    assert plan.target.version == "2.0.0"
    client.get.assert_called_once_with("/api/v1/skills/my-skill")
    client.post.assert_called_once_with(
        "/api/v1/resolve",
        json={"skill": "my-skill", "version": "2.0.0"},
    )
