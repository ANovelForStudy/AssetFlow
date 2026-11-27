"""HTTP callback adapter for asset-service-owned state transitions."""

from dataclasses import asdict

import httpx

from src.application.analysis import Analysis
from src.application.errors import AssetRemovedError
from src.infrastructure.telemetry import carrier


class AssetServiceClient:
    """Report asynchronous processing results without accessing another service's DB."""

    def __init__(self, base_url: str, token: str) -> None:
        self._client = httpx.Client(
            base_url=base_url, timeout=10.0, headers={"X-Worker-Token": token}
        )

    def close(self) -> None:
        """Release the callback connection pool during shutdown."""
        self._client.close()

    def mark_ready(
        self,
        *,
        asset_id: str,
        preview_object_key: str,
        analysis: Analysis | None = None,
        version_id: str | None = None,
    ) -> None:
        """Tell asset-service that a preview was stored successfully."""
        response = self._client.post(
            f"/internal/assets/{asset_id}/processing-result",
            headers=carrier(),
            json={
                "status": "ready",
                "version_id": version_id,
                "preview_object_key": preview_object_key,
                "analysis": asdict(analysis) if analysis is not None else None,
            },
        )
        if response.status_code == httpx.codes.NOT_FOUND:
            raise AssetRemovedError
        response.raise_for_status()

    def mark_failed(
        self, *, asset_id: str, processing_error: str, version_id: str | None = None
    ) -> None:
        """Tell asset-service that processing failed permanently."""
        response = self._client.post(
            f"/internal/assets/{asset_id}/processing-result",
            json={
                "status": "failed",
                "processing_error": processing_error,
                "version_id": version_id,
            },
            headers=carrier(),
        )
        if response.status_code == httpx.codes.NOT_FOUND:
            return
        response.raise_for_status()
