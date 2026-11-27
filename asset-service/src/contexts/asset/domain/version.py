"""Independently processed, immutable file revisions."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from src.contexts.asset.domain.value_objects import AssetStatus


@dataclass(frozen=True, slots=True, kw_only=True)
class Version:
    """Preserve content and provenance while processing reaches a terminal state."""

    id: UUID
    number: int
    uploader_id: UUID
    uploader_name: str
    filename: str
    content_type: str
    size_bytes: int
    object_key: str
    created_at: datetime
    status: AssetStatus = AssetStatus.PROCESSING
    preview_object_key: str | None = None
    processing_error: str | None = None

    def complete(self, preview: str | None, error: str | None) -> "Version":
        """Accept the first terminal result; retries cannot change its outcome."""
        if self.status in {AssetStatus.READY, AssetStatus.FAILED}:
            return self
        if (preview is None) == (error is None):
            raise ValueError("Exactly one processing outcome is required")
        return replace(
            self,
            status=AssetStatus.READY if preview is not None else AssetStatus.FAILED,
            preview_object_key=preview,
            processing_error=error,
        )
