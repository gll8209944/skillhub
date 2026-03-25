"""Defaults when ~/.skillhub/config.toml is absent and env vars are unset.

Use `skillhub config discover <api-origin>` so the server returns public registry + Keycloak URLs.
"""

from __future__ import annotations

# 与 skillhub 本地 docker-compose 中 Keycloak 暴露端口一致；API 默认本机 uvicorn 8000
DEFAULT_REGISTRY_URL = "http://127.0.0.1:8000"
DEFAULT_KEYCLOAK_URL = "http://127.0.0.1:28080"
