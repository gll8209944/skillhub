"""Unit tests for StatsService (SH-09)."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from skillhub.services.stats_service import StatsService


def _fake_skill(name: str = "test-skill", download_count: int = 0) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.uuid4(),
        name=name,
        download_count=download_count,
    )


@pytest.mark.anyio
async def test_record_download_increments_count() -> None:
    session = AsyncMock()
    skill = _fake_skill(download_count=5)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = skill
    session.execute.return_value = mock_result

    svc = StatsService(session=session)
    assert await svc.record_download("test-skill", "1.0.0", "cli", "abc123") is True

    assert skill.download_count == 6
    session.add.assert_called_once()
    session.flush.assert_awaited_once()
    session.commit.assert_awaited_once()


@pytest.mark.anyio
async def test_record_download_unknown_skill_returns_false() -> None:
    session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    session.execute.return_value = mock_result

    svc = StatsService(session=session)
    assert await svc.record_download("ghost", "1.0.0") is False

    session.add.assert_not_called()
    session.flush.assert_not_awaited()


@pytest.mark.anyio
async def test_get_download_trends_fills_window() -> None:
    session = AsyncMock()
    from datetime import UTC, datetime

    today = datetime.now(UTC).date()
    mock_row = SimpleNamespace(day=today, downloads=4)
    mock_result = MagicMock()
    mock_result.all.return_value = [mock_row]
    session.execute.return_value = mock_result

    svc = StatsService(session=session, cache=None)
    trends = await svc.get_download_trends(days=5)
    assert len(trends) == 5
    today_point = next(p for p in trends if p["date"] == today.isoformat())
    assert today_point["downloads"] == 4
    assert sum(int(p["downloads"]) for p in trends) == 4


@pytest.mark.anyio
async def test_get_top_skills() -> None:
    session = AsyncMock()
    rows = [
        SimpleNamespace(name="popular", display_name="Popular", download_count=100, latest_version="2.0.0"),
        SimpleNamespace(name="medium", display_name="Medium", download_count=50, latest_version="1.0.0"),
    ]
    mock_result = MagicMock()
    mock_result.all.return_value = rows
    session.execute.return_value = mock_result

    svc = StatsService(session=session)
    result = await svc.get_top_skills(limit=10)

    assert len(result) == 2
    assert result[0]["name"] == "popular"
    assert result[0]["download_count"] == 100
    assert result[1]["name"] == "medium"
