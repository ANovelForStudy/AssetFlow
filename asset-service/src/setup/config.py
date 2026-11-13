"""Runtime settings read from environment variables."""

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    """Configuration owned by asset-service rather than its framework."""

    database_url: str
    broker_url: str

    @classmethod
    def from_environment(cls) -> "Settings":
        """Build settings with a local PostgreSQL development default."""
        return cls(
            database_url=os.getenv(
                "ASSET_SERVICE_DATABASE_URL",
                "postgresql+asyncpg://assetflow:assetflow@localhost:5432/assetflow",
            ),
            broker_url=os.getenv(
                "ASSET_SERVICE_BROKER_URL",
                "amqp://assetflow:assetflow@localhost:5672/",
            ),
        )
