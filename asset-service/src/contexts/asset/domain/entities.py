"""Asset aggregate root and its behaviour."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID, uuid4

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
from src.contexts.asset.domain.version import Version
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
    current_version_id: UUID | None = None
    versions: list[Version] = field(default_factory=list)
    deleted_at: datetime | None = None
    purge_after: datetime | None = None

    def initialize_version(self, uploader_name: str = "") -> None:
        """Capture the first revision without changing existing public identifiers."""
        if self.versions:
            return
        self.current_version_id = self.id
        self.versions.append(
            Version(
                id=self.id,
                number=1,
                uploader_id=self.owner_id,
                uploader_name=uploader_name,
                filename=self.original_filename.value,
                content_type=self.content_type.value,
                size_bytes=self.size.value,
                object_key=self.object_key.value,
                created_at=self.created_at,
                status=self.status,
                preview_object_key=(
                    self.preview_object_key.value if self.preview_object_key else None
                ),
                processing_error=self.processing_error,
            )
        )

    def version(self, identifier: UUID) -> Version:
        """Find a revision only inside this aggregate."""
        for version in self.versions:
            if version.id == identifier:
                return version
        raise ValueError("Version unavailable")

    def append_version(self, version: Version) -> None:
        """Append exactly the next revision while retaining the current content."""
        if self.deleted_at is not None:
            raise ValueError("Restore the asset before uploading a version")
        if version.number != len(self.versions) + 1:
            raise ValueError("Invalid version sequence")
        if any(item.id == version.id for item in self.versions):
            raise ValueError("Duplicate version")
        self.versions.append(version)
        self.touch()

    def select_version(self, identifier: UUID) -> None:
        """Make a successfully processed revision the current content."""
        version = self.version(identifier)
        if self.deleted_at is not None or version.status is not AssetStatus.READY:
            raise ValueError("Only a ready version of an active asset can be selected")
        self._apply_version(version)

    def complete_version(
        self, identifier: UUID, preview: str | None, error: str | None
    ) -> None:
        """Apply a callback without letting a late older result replace newer content."""
        previous = self.version(identifier)
        version = previous.complete(preview, error)
        if version is previous:
            return
        self.versions[self.versions.index(previous)] = version
        if identifier == self.current_version_id or (
            version.status is AssetStatus.READY and version == self.versions[-1]
        ):
            self._apply_version(version)
        self.touch()

    def _apply_version(self, version: Version) -> None:
        self.current_version_id = version.id
        self.original_filename = OriginalFilename(version.filename)
        self.content_type = MimeType(version.content_type)
        self.size = AssetSize(version.size_bytes)
        self.object_key = ObjectKey(version.object_key)
        self.status = version.status
        self.preview_object_key = (
            ObjectKey(version.preview_object_key)
            if version.preview_object_key is not None
            else None
        )
        self.processing_error = version.processing_error
        self.touch()

    def discard(self, now: datetime) -> None:
        """Hide all versions together for a thirty-day recovery period."""
        if self.deleted_at is None:
            self.deleted_at = now
            self.purge_after = now + timedelta(days=30)
            self.touch()

    def restore(self, now: datetime) -> None:
        """Restore only while the retention deadline has not elapsed."""
        if self.purge_after is not None and now >= self.purge_after:
            raise ValueError("Recovery period has expired")
        self.deleted_at = None
        self.purge_after = None
        self.touch()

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
        """Start processing before capturing the first immutable revision."""
        if self.versions or self.status is not AssetStatus.UPLOADED:
            raise InvalidAssetStateError("Only a new asset can start initial processing")
        self.status = AssetStatus.PROCESSING
        self.processing_error = None
        self.touch()
