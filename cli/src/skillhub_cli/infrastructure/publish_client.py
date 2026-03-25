"""HTTP client for the SkillHub publish API."""

from __future__ import annotations

import httpx

from skillhub_cli.core.errors import VersionConflictError
from skillhub_cli.domain.manifest import SkillManifest


class PublishClient:
    def __init__(self, http_client: httpx.Client | None) -> None:
        if http_client is None:
            # Fallback client for SKILLHUB_SKIP_AUTH
            self._http = httpx.Client(base_url="http://localhost:8100")
        else:
            self._http = http_client

    def create_skill(self, manifest: SkillManifest) -> dict:
        resp = self._http.post(
            "/api/v1/skills",
            json={
                "name": manifest.name,
                "description": manifest.description,
                "tags": manifest.keywords,
            },
        )
        if resp.status_code == 409:
            return {"exists": True}
        resp.raise_for_status()
        return resp.json()

    def upload_version(
        self, name: str, version: str, tarball: bytes, sha256: str
    ) -> dict:
        resp = self._http.post(
            f"/api/v1/skills/{name}/versions",
            files={"file": (f"{name}-{version}.tar.gz", tarball, "application/gzip")},
            data={"version": version, "sha256_digest": sha256},
        )
        if resp.status_code == 409:
            raise VersionConflictError(name, version)
        resp.raise_for_status()
        return resp.json()
