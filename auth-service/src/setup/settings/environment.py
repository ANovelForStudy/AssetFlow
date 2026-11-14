"""Validated environment configuration for the authentication service."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Secrets are supplied by deployment configuration, never source code."""

    model_config = SettingsConfigDict(env_prefix="AUTH_", extra="ignore")

    database_url: SecretStr
    valkey_url: SecretStr
    private_key_path: str
    issuer: str = "http://localhost:8080/api/auth"
    audience: str = "assetflow"
    origin: str = "http://localhost:8080"
    client_id: str = "assetflow-web"
    redirect_uri: str = "http://localhost:8080/callback"
    secure_cookies: bool = False
    github_client_id: str = ""
    github_client_secret: SecretStr = SecretStr("")
    google_client_id: str = ""
    google_client_secret: SecretStr = SecretStr("")
