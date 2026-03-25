"""SH-24: CLI against real Docker stack + uvicorn (Level 1).

Auth: Keycloak ROPC via ``skillhub-api`` client (allowed by realm); credentials written to
``~/.skillhub/credentials.json`` — satisfies EP 「Device Auth 或 mock token」 for CI.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import tarfile
import time
import uuid
from pathlib import Path

import httpx
import pytest

pytestmark = pytest.mark.e2e

_SKILLHUB_ROOT = Path(__file__).resolve().parents[2]
_CLI_PROJECT = _SKILLHUB_ROOT / "cli"


def _api() -> str:
    return os.environ.get("SKILLHUB_E2E_API_URL", "http://127.0.0.1:8899").rstrip("/")


def _kc() -> str:
    return os.environ.get("SKILLHUB_E2E_KEYCLOAK_URL", "http://127.0.0.1:28080").rstrip("/")


def _skip_if_disabled() -> None:
    if os.environ.get("SKILLHUB_CLI_E2E") != "1":
        pytest.skip("Set SKILLHUB_CLI_E2E=1 with Compose + API (see scripts/e2e/run.sh)")


def _wait_healthy(timeout_s: float = 180.0) -> None:
    deadline = time.time() + timeout_s
    last_err = ""
    while time.time() < deadline:
        try:
            r = httpx.get(f"{_api()}/api/v1/health", timeout=5.0)
            if r.status_code == 200:
                body = r.json()
                if body.get("status") == "healthy":
                    return
                last_err = json.dumps(body)[:500]
        except OSError as exc:
            last_err = str(exc)
        time.sleep(2.0)
    pytest.fail(f"API did not become healthy in {timeout_s}s: {last_err}")


def _password_grant_token_pair() -> dict[str, object]:
    r = httpx.post(
        f"{_kc()}/realms/skillhub/protocol/openid-connect/token",
        data={
            "grant_type": "password",
            "client_id": "skillhub-api",
            "client_secret": "skillhub-api-secret",
            "username": "developer",
            "password": "dev123",
        },
        timeout=60.0,
    )
    r.raise_for_status()
    d = r.json()
    now = time.time()
    return {
        "access_token": d["access_token"],
        "refresh_token": d["refresh_token"],
        "expires_at": now + float(d["expires_in"]),
        "refresh_expires_at": now + float(d.get("refresh_expires_in", d["expires_in"])),
        "token_type": d.get("token_type", "Bearer"),
    }


def _make_tarball(manifest: dict[str, object]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        raw = json.dumps(manifest).encode()
        info = tarfile.TarInfo(name="skill.json")
        info.size = len(raw)
        tar.addfile(info, io.BytesIO(raw))
        readme = b"# e2e\n"
        ri = tarfile.TarInfo(name="README.md")
        ri.size = len(readme)
        tar.addfile(ri, io.BytesIO(readme))
        sk = b"# e2e skill\n\nentry body\n"
        sk_i = tarfile.TarInfo(name="SKILL.md")
        sk_i.size = len(sk)
        tar.addfile(sk_i, io.BytesIO(sk))
    return buf.getvalue()


def _run_skillhub(home: Path, cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["SKILLHUB_REGISTRY_URL"] = _api()
    env["SKILLHUB_KEYCLOAK_URL"] = _kc()
    return subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(_CLI_PROJECT),
            "skillhub",
            *args,
        ],
        env=env,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )


@pytest.fixture(scope="module")
def _stack_ready() -> None:
    _skip_if_disabled()
    _wait_healthy()


@pytest.fixture
def e2e_home(tmp_path: Path) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    skillhub_dir = home / ".skillhub"
    skillhub_dir.mkdir(parents=True)
    cred = skillhub_dir / "credentials.json"
    cred.write_text(json.dumps(_password_grant_token_pair()), encoding="utf-8")
    cred.chmod(0o600)
    return home


def test_e2e_01_whoami_after_token_seed(_stack_ready: None, e2e_home: Path) -> None:
    """TC-24-04 surrogate: session established (mock token) + ``whoami`` OK."""
    proj = e2e_home.parent / "proj"
    proj.mkdir()
    (proj / ".cursor").mkdir()
    r = _run_skillhub(e2e_home, proj, "whoami")
    assert r.returncode == 0, f"stderr={r.stderr!r} stdout={r.stdout!r}"


def test_e2e_02_search(_stack_ready: None, e2e_home: Path) -> None:
    """TC-24-05: ``search`` hits real marketplace API."""
    proj = e2e_home.parent / "proj2"
    proj.mkdir()
    r = _run_skillhub(e2e_home, proj, "search", "zznonexistent")
    assert r.returncode == 0, r.stderr


def test_e2e_03_info_install_roundtrip(_stack_ready: None, e2e_home: Path) -> None:
    """TC-24-06 + TC-24-07: publish via HTTP, then ``info`` + ``install``."""
    name = f"cli-e2e-{uuid.uuid4().hex[:10]}"
    token = _password_grant_token_pair()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = httpx.post(f"{_api()}/api/v1/skills", json={"name": name}, headers=headers, timeout=60.0)
    assert r.status_code == 201, r.text

    tarball = _make_tarball(
        {
            "name": name,
            "version": "1.0.0",
            "description": "SH-24 CLI E2E",
        }
    )
    r2 = httpx.post(
        f"{_api()}/api/v1/skills/{name}/versions",
        headers=headers,
        files={"file": (f"{name}.tar.gz", tarball, "application/gzip")},
        data={"changelog": "e2e"},
        timeout=120.0,
    )
    assert r2.status_code == 201, r2.text

    proj = e2e_home.parent / "proj3"
    proj.mkdir()
    (proj / ".cursor").mkdir()

    ri = _run_skillhub(e2e_home, proj, "info", name)
    assert ri.returncode == 0, ri.stderr
    assert name in ri.stdout

    ins = _run_skillhub(e2e_home, proj, "install", f"{name}@1.0.0", "-y", "--agent", "cursor")
    assert ins.returncode == 0, ins.stderr
    skill_dir = proj / ".cursor" / "skills" / name
    assert skill_dir.is_dir()
    assert (skill_dir / "skill.json").is_file() or (skill_dir / "README.md").is_file()
