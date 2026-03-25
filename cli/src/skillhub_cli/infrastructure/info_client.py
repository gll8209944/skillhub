"""InfoClient — skill detail / version history API wrapper."""

from __future__ import annotations

import httpx

from skillhub_cli.core.errors import PackageNotFoundError, SkillHubCLIError


class InfoClient:
    def __init__(self, http_client: httpx.Client) -> None:
        self._http = http_client

    def get_skill(self, name: str) -> dict:
        resp = self._http.get(f"/api/v1/skills/{name}")
        if resp.status_code == 404:
            raise PackageNotFoundError(name)
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise SkillHubCLIError(f"Info failed: HTTP {exc.response.status_code}") from exc
        return resp.json()

    def get_versions(self, name: str) -> list[dict]:
        """Build version history from GET /skills/{name} (`versions` on detail response)."""
        data = self.get_skill(name)
        raw_versions = data.get("versions") or []
        rows: list[dict] = []
        for v in raw_versions:
            if not isinstance(v, dict):
                continue
            pub = v.get("published_at")
            created = pub if isinstance(pub, str) else (pub or "") if pub is not None else ""
            rows.append(
                {
                    "version": v.get("version", ""),
                    "created_at": created,
                    "changelog": (v.get("changelog") or "")[:80],
                }
            )
        return rows
