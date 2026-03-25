"""Unit tests for MarketplaceService (SH-09)."""

from __future__ import annotations

from skillhub.schemas.marketplace import MarketplaceResponse, MarketplaceSkill


class TestMarketplaceSchemas:
    def test_marketplace_skill_roundtrip(self) -> None:
        data = {
            "name": "test-skill",
            "namespace": "default",
            "display_name": "Test Skill",
            "description": "A test",
            "latest_version": "1.0.0",
            "download_count": 42,
            "tags": ["ml", "vision"],
            "category": "general",
        }
        skill = MarketplaceSkill(**data)
        assert skill.name == "test-skill"
        assert skill.download_count == 42
        assert skill.tags == ["ml", "vision"]

    def test_marketplace_response_defaults(self) -> None:
        from datetime import UTC, datetime

        resp = MarketplaceResponse(skills=[], generated_at=datetime.now(UTC))
        assert resp.schema_version == "1.0"
        assert resp.skills == []

    def test_marketplace_response_with_skills(self) -> None:
        from datetime import UTC, datetime

        skill = MarketplaceSkill(
            name="a",
            namespace="default",
            display_name="A",
            description="desc",
            latest_version="2.0.0",
            download_count=100,
            tags=[],
            category="ml",
        )
        resp = MarketplaceResponse(skills=[skill], generated_at=datetime.now(UTC))
        assert len(resp.skills) == 1
        assert resp.skills[0].category == "ml"
