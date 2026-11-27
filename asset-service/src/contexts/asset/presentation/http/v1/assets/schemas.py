"""msgspec request and response schemas for asset endpoints."""

from datetime import datetime
from uuid import UUID

import msgspec

from src.contexts.asset.domain.entities import Asset


class RegisterAssetRequest(msgspec.Struct, kw_only=True):
    """Metadata received after a client uploads an original object."""

    owner_id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    object_key: str


class AssetResponse(msgspec.Struct, kw_only=True):
    """Public HTTP representation of an asset aggregate."""

    id: UUID
    owner_id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    object_key: str
    status: str
    preview_object_key: str | None
    processing_error: str | None
    created_at: datetime
    updated_at: datetime
    current_version_id: UUID | None = None
    deleted_at: datetime | None = None
    purge_after: datetime | None = None

    @classmethod
    def from_domain(cls, asset: Asset) -> "AssetResponse":
        """Map the framework-free aggregate to its public response contract."""
        return cls(
            id=asset.id,
            owner_id=asset.owner_id,
            original_filename=asset.original_filename.value,
            content_type=asset.content_type.value,
            size_bytes=asset.size.value,
            object_key=asset.object_key.value,
            status=asset.status.value,
            preview_object_key=(
                asset.preview_object_key.value
                if asset.preview_object_key is not None
                else None
            ),
            processing_error=asset.processing_error,
            created_at=asset.created_at,
            updated_at=asset.updated_at,
            current_version_id=asset.current_version_id,
            deleted_at=asset.deleted_at,
            purge_after=asset.purge_after,
        )
