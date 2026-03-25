"""SearchClient — marketplace search API wrapper."""

from __future__ import annotations

import httpx

from skillhub_cli.core.errors import SkillHubCLIError

DEFAULT_SEARCH_PAGE_SIZE = 20


class SearchClient:
    def __init__(self, http_client: httpx.Client) -> None:
        self._http = http_client

    def search(
        self,
        query: str,
        *,
        tags: list[str] | None = None,
        sort: str = "name",
        page: int = 1,
        size: int = DEFAULT_SEARCH_PAGE_SIZE,
    ) -> dict:
        params: dict = {
            "q": query,
            "page": page,
            "size": size,
            "sort": sort,
        }
        if tags:
            params["tags"] = ",".join(tags)
        try:
            resp = self._http.get("/api/v1/skills", params=params)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise SkillHubCLIError(f"Search failed: HTTP {exc.response.status_code}") from exc
        return resp.json()
