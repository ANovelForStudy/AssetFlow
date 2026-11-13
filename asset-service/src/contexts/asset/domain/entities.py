"""Asset aggregate root and its behaviour."""

from dataclasses import dataclass
from uuid import uuid4

from src.contexts.asset.domain.errors import InvalidAssetStateError
from src.contexts.asset.domain.value_objects import (
    AssetId,
    AssetSize,
    AssetStatus,
    MimeType,
    ObjectKey,
    OriginalFilename,
    OwnerId,
)
from src.shared.domain.aggregate import Aggregate


@dataclass(eq=False, kw_only=True)
class Asset(Aggregate[AssetId]):
    """Metadata and lifecycle for one user-owned stored object."""

    owner_id: OwnerId
    original_filename: OriginalFilename
    content_type: MimeType
    size: AssetSize
    object_key: ObjectKey
    status: AssetStatus = AssetStatus.UPLOADED
    preview_object_key: ObjectKey | None = None
    processing_error: str | None = None

    @classmethod
    def register(
        cls,
        *,
        owner_id: OwnerId,
        original_filename: OriginalFilename,
        content_type: MimeType,
        size: AssetSize,
        object_key: ObjectKey,
    ) -> "Asset":
        """Create metadata for a successfully stored original file."""
        return cls(
            id=AssetId(uuid4()),
            owner_id=owner_id,
            original_filename=original_filename,
            content_type=content_type,
            size=size,
            object_key=object_key,
        )

    def start_processing(self) -> None:
        """Move an uploaded or failed asset to background processing."""
        if self.status not in {AssetStatus.UPLOADED, AssetStatus.FAILED}:
            raise InvalidAssetStateError(
                "Only uploaded or failed assets can start processing"
            )
        self.status = AssetStatus.PROCESSING
        self.processing_error = None
        self.touch()

    def mark_ready(self, preview_object_key: ObjectKey | None = None) -> None:
        """Record a completed processor result and optional generated preview."""
        if self.status is not AssetStatus.PROCESSING:
            raise InvalidAssetStateError("Only processing assets can become ready")
        self.status = AssetStatus.READY
        self.preview_object_key = preview_object_key
        self.processing_error = None
        self.touch()

    def mark_failed(self, reason: str) -> None:
        """Record a terminal processing failure with an operator-readable reason."""
        if self.status is not AssetStatus.PROCESSING:
            raise InvalidAssetStateError("Only processing assets can fail")
        normalized_reason = reason.strip()
        if not normalized_reason:
            raise InvalidAssetStateError("A processing failure reason is required")
        self.status = AssetStatus.FAILED
        self.processing_error = normalized_reason
        self.touch()
