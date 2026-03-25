"""Download skill tarball and verify integrity."""

from __future__ import annotations

import hashlib

import httpx

from skillhub_cli.core.errors import IntegrityError, PackageNotFoundError


class ArtifactFetcher:
    def __init__(self, http_client: httpx.Client) -> None:
        self._http = http_client

    def download(self, name: str, version: str) -> tuple[bytes, str]:
        """Download tarball, return (bytes, server_sha256)."""
        resp = self._http.get(
            f"/api/v1/skills/{name}/versions/{version}/download",
        )
        if resp.status_code == 404:
            raise PackageNotFoundError(name, version)
        resp.raise_for_status()

        content_type = resp.headers.get("content-type", "")
        if "application/json" in content_type:
            payload = resp.json()
            download_url = payload.get("download_url")
            if not download_url:
                raise PackageNotFoundError(name, version)

            meta = self._http.get(f"/api/v1/skills/{name}/versions/{version}")
            if meta.status_code == 404:
                raise PackageNotFoundError(name, version)
            meta.raise_for_status()

            data_resp = self._http.get(download_url)
            data_resp.raise_for_status()
            expected_sha = meta.json().get("checksum_sha256", "")
            return data_resp.content, expected_sha

        data = resp.content
        expected_sha = resp.headers.get("x-sha256", "")
        return data, expected_sha

    @staticmethod
    def verify(data: bytes, expected_sha: str) -> bool:
        return hashlib.sha256(data).hexdigest() == expected_sha

    def download_verified(self, name: str, version: str) -> bytes:
        """Download + verify in one step."""
        data, expected_sha = self.download(name, version)
        if expected_sha and not self.verify(data, expected_sha):
            raise IntegrityError(name, version)
        return data
