"""Runtime settings read from environment variables."""

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    """Configuration owned by asset-service rather than its framework."""

    database_url: str
    broker_url: str
    s3_endpoint: str
    s3_access_key: str
    s3_secret_key: str
    s3_bucket: str
    auth_url: str
    worker_token: str
    search_url: str
    search_password: str
    mongo_url: str

    @classmethod
    def from_environment(cls) -> "Settings":
        """Build settings with a local PostgreSQL development default."""
        return cls(
            s3_endpoint=os.environ["ASSET_S3_ENDPOINT"],
            s3_access_key=os.environ["ASSET_S3_ACCESS_KEY"],
            s3_secret_key=os.environ["ASSET_S3_SECRET_KEY"],
            s3_bucket=os.environ["ASSET_S3_BUCKET"],
            auth_url=os.environ["ASSET_AUTH_URL"],
            worker_token=os.environ["ASSET_WORKER_TOKEN"],
            search_url=os.environ["ASSET_SEARCH_URL"],
            search_password=os.environ["ASSET_SEARCH_PASSWORD"],
            mongo_url=os.environ["ASSET_MONGO_URL"],
            database_url=os.getenv(
                "ASSET_SERVICE_DATABASE_URL",
                "postgresql+asyncpg://assetflow:assetflow@localhost:5432/assetflow",
            ),
            broker_url=os.getenv(
                "ASSET_SERVICE_BROKER_URL",
                "amqp://assetflow:assetflow@localhost:5672/",
            ),
        )
