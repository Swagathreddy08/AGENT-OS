from urllib.parse import urlsplit

from cryptography.fernet import Fernet
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.exc import ArgumentError
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AgentOS"
    environment: str = "development"
    postgres_db: str = "agentos"
    postgres_user: str = "agentos"
    postgres_password: str = ""
    database_url: str = "postgresql+asyncpg://agentos:agentos@localhost:5432/agentos"
    redis_url: str = "redis://localhost:6379/0"
    caddy_site: str = ":80"
    jwt_secret: str = "development-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 7
    cors_origins: str = "http://localhost:3000"
    docs_enabled: bool = True
    openai_api_key: str = ""
    github_webhook_secret: str = ""
    encryption_key: str = ""
    http_allowed_hosts: str = ""
    database_allowed_hosts: str = ""

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.environment.lower() in {"production", "prod"}:
            if (
                len(self.jwt_secret) < 32
                or self.jwt_secret == "development-secret-change-me"
                or self.jwt_secret.lower().startswith("replace-")
            ):
                raise ValueError("JWT_SECRET must contain at least 32 characters in production")
            if len(self.github_webhook_secret) < 32 or self.github_webhook_secret.lower().startswith("replace-"):
                raise ValueError("GITHUB_WEBHOOK_SECRET must contain at least 32 characters in production")
            try:
                Fernet(self.encryption_key.encode())
            except (ValueError, TypeError) as exc:
                raise ValueError("ENCRYPTION_KEY must be a valid Fernet key in production") from exc

            if self.docs_enabled:
                raise ValueError("DOCS_ENABLED must be false in production")

            origins = self.cors_origin_list()
            parsed_origins = [urlsplit(origin) for origin in origins]
            if not origins or any(
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.path
                or parsed.query
                or parsed.fragment
                or "*" in origin
                for origin, parsed in zip(origins, parsed_origins)
            ):
                raise ValueError("CORS_ORIGINS must contain only exact HTTPS origins in production")

            try:
                database_url = make_url(self.database_url)
            except (ArgumentError, ValueError, TypeError) as exc:
                raise ValueError("DATABASE_URL must be a valid PostgreSQL URL in production") from exc
            if (
                database_url.drivername != "postgresql+asyncpg"
                or not database_url.host
                or database_url.host.lower() in {"localhost", "127.0.0.1", "::1"}
                or database_url.username != self.postgres_user
                or database_url.database != self.postgres_db
                or database_url.password != self.postgres_password
                or not self.postgres_password
                or len(self.postgres_password) < 24
                or self.postgres_password.lower().startswith("replace-")
            ):
                raise ValueError(
                    "DATABASE_URL must match POSTGRES_DB, POSTGRES_USER, and POSTGRES_PASSWORD, "
                    "and use a remote PostgreSQL host with a strong password in production"
                )

            try:
                redis_url = make_url(self.redis_url)
            except (ArgumentError, ValueError, TypeError) as exc:
                raise ValueError("REDIS_URL must be a valid Redis URL in production") from exc
            if (
                redis_url.get_backend_name() != "redis"
                or not redis_url.host
                or redis_url.host.lower() in {"localhost", "127.0.0.1", "::1"}
            ):
                raise ValueError("REDIS_URL must point to a remote Redis service in production")

            try:
                caddy_site = urlsplit(f"//{self.caddy_site}")
                valid_caddy_site = (
                    bool(caddy_site.hostname)
                    and "." in caddy_site.hostname
                    and caddy_site.port is None
                    and not caddy_site.username
                    and not caddy_site.password
                    and not caddy_site.path
                    and not caddy_site.query
                    and not caddy_site.fragment
                    and "*" not in self.caddy_site
                )
            except ValueError:
                valid_caddy_site = False
            if not valid_caddy_site:
                raise ValueError("CADDY_SITE must be set to your public domain in production")
        return self

    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def http_allowed_host_list(self) -> list[str]:
        return [host.strip().lower() for host in self.http_allowed_hosts.split(",") if host.strip()]

    def database_allowed_host_list(self) -> list[str]:
        return [host.strip().lower() for host in self.database_allowed_hosts.split(",") if host.strip()]

settings = Settings()
