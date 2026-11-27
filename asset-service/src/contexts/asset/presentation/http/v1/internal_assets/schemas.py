"""msgspec schemas for worker-to-asset-service callbacks."""

from uuid import UUID

import msgspec

from src.contexts.asset.application.analysis import Analysis


class ProcessingResultRequest(msgspec.Struct, kw_only=True):
    """Terminal result reported by worker-service."""

    status: str
    version_id: UUID | None = None
    preview_object_key: str | None = None
    processing_error: str | None = None
    analysis: Analysis | None = None
