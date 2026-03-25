"""Application configuration via Pydantic Settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "SkillHub"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://skillhub:skillhub@localhost:25432/skillhub"
    redis_url: str = "redis://localhost:26379/0"

    minio_endpoint: str = "localhost:29000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "skillhub-packages"
    minio_secure: bool = False
    minio_public_endpoint: str = ""

    keycloak_url: str = "http://localhost:28080"
    keycloak_realm: str = "skillhub"
    keycloak_client_id: str = "skillhub-api"

    # Public URLs returned by GET /api/v1/public/cli-config (CLI `config discover`).
    # Leave empty to derive registry_url from the incoming request Host/scheme.
    public_api_base_url: str = ""
    public_keycloak_url: str = ""

    jwt_algorithm: str = "RS256"

    api_rate_limit: int = 100
    api_rate_window: int = 60

    cors_origins: str = "http://localhost:5180,http://127.0.0.1:5180"

    model_config = {"env_prefix": "SKILLHUB_", "env_file": ".env", "case_sensitive": False}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
