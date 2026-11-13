"""msgspec schemas for worker-to-asset-service callbacks."""

import msgspec


class ProcessingResultRequest(msgspec.Struct, kw_only=True):
    """Terminal result reported by worker-service."""

    status: str
    preview_object_key: str | None = None
    processing_error: str | None = None
