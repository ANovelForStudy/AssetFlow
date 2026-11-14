"""Environment-based configuration for the processing worker."""

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    """External endpoints and credentials used by worker-service."""

    broker_url: str
    s3_endpoint: str
    s3_access_key: str
    s3_secret_key: str
    s3_bucket: str
    asset_service_url: str
    worker_token: str

    @classmethod
    def from_environment(cls) -> "Settings":
        """Read local defaults suitable for running the worker outside Docker."""
        return cls(
            worker_token=os.environ["WORKER_TOKEN"],
            broker_url=os.getenv(
                "WORKER_BROKER_URL", "amqp://assetflow:assetflow@localhost:5672/"
            ),
            s3_endpoint=os.getenv("WORKER_S3_ENDPOINT", "http://localhost:9000"),
            s3_access_key=os.getenv("WORKER_S3_ACCESS_KEY", "assetflow"),
            s3_secret_key=os.getenv("WORKER_S3_SECRET_KEY", "assetflow-secret"),
            s3_bucket=os.getenv("WORKER_S3_BUCKET", "assetflow-assets"),
            asset_service_url=os.getenv(
                "WORKER_ASSET_SERVICE_URL", "http://localhost:8000"
            ),
        )
