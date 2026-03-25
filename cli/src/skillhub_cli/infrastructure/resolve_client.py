"""Client for the /resolve dependency resolution API."""

from __future__ import annotations

import httpx

from skillhub_cli.core.errors import DependencyResolutionError, PackageNotFoundError
from skillhub_cli.domain.install import InstallPlan, ResolvedPackage


class ResolveClient:
    def __init__(self, http_client: httpx.Client) -> None:
        self._http = http_client

    def resolve(self, name: str, version: str | None = None) -> InstallPlan:
        resolved_version = version or self._get_latest_version(name)
        body = {"skill": name, "version": resolved_version}
        resp = self._http.post("/api/v1/resolve", json=body)
        if resp.status_code == 404:
            raise PackageNotFoundError(name, resolved_version)
        if resp.status_code == 422:
            detail = resp.json().get("detail", resp.text)
            raise DependencyResolutionError(str(detail))
        resp.raise_for_status()
        data = resp.json()
        return self._parse(name, data)

    def _get_latest_version(self, name: str) -> str:
        resp = self._http.get(f"/api/v1/skills/{name}")
        if resp.status_code == 404:
            raise PackageNotFoundError(name, "")
        resp.raise_for_status()
        data = resp.json()
        latest_version = data.get("latest_version")
        if not latest_version:
            raise DependencyResolutionError(f"Skill '{name}' has no published versions")
        return str(latest_version)

    @staticmethod
    def _parse(target_name: str, data: dict) -> InstallPlan:
        resolved = data.get("install_order", [])
        deps: list[ResolvedPackage] = []
        target: ResolvedPackage | None = None
        for item in resolved:
            pkg = ResolvedPackage(
                name=item["name"],
                version=item["version"],
                sha256=item.get("sha256", ""),
            )
            if item["name"] == target_name:
                target = pkg
            else:
                deps.append(pkg)
        if target is None:
            target = ResolvedPackage(name=target_name, version="latest", sha256="")
        return InstallPlan(target=target, dependencies=deps)
