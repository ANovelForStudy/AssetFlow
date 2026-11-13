"""Value objects used by the asset aggregate."""

from dataclasses import dataclass
from enum import StrEnum
from typing import NewType, override
from uuid import UUID

from src.contexts.asset.domain.errors import InvalidAssetFieldError
from src.shared.domain.value_object import ValueObject

AssetId = NewType("AssetId", UUID)
OwnerId = NewType("OwnerId", UUID)

MAX_ASSET_SIZE_BYTES = 100 * 1024 * 1024
MAX_FILENAME_LENGTH = 255
MAX_MIME_TYPE_LENGTH = 255


@dataclass(frozen=True, slots=True)
class OriginalFilename(ValueObject):
    """User-provided source filename without any path segments."""

    value: str

    @override
    def _validate(self) -> None:
        normalized_value = self.value.strip()
        if not normalized_value or len(normalized_value) > MAX_FILENAME_LENGTH:
            raise InvalidAssetFieldError(
                "Original filename must contain 1 to 255 characters"
            )
        if "/" in normalized_value or "\\" in normalized_value:
            raise InvalidAssetFieldError("Original filename must not contain a path")
        object.__setattr__(self, "value", normalized_value)


@dataclass(frozen=True, slots=True)
class MimeType(ValueObject):
    """Normalised MIME type declared for an uploaded asset."""

    value: str

    @override
    def _validate(self) -> None:
        normalized_value = self.value.strip().lower()
        if "/" not in normalized_value or normalized_value.count("/") != 1:
            raise InvalidAssetFieldError("MIME type must have type/subtype format")
        if len(normalized_value) > MAX_MIME_TYPE_LENGTH or any(
            char.isspace() for char in normalized_value
        ):
            raise InvalidAssetFieldError(
                "MIME type must not contain whitespace or exceed 255 characters"
            )
        object.__setattr__(self, "value", normalized_value)


@dataclass(frozen=True, slots=True)
class AssetSize(ValueObject):
    """Validated source object size in bytes."""

    value: int

    @override
    def _validate(self) -> None:
        if not 0 < self.value <= MAX_ASSET_SIZE_BYTES:
            message = f"Asset size must be between 1 and {MAX_ASSET_SIZE_BYTES} bytes"
            raise InvalidAssetFieldError(message)


@dataclass(frozen=True, slots=True)
class ObjectKey(ValueObject):
    """Provider-neutral, relative key of an object in binary storage."""

    value: str

    @override
    def _validate(self) -> None:
        normalized_value = self.value.strip()
        if (
            not normalized_value
            or normalized_value.startswith("/")
            or ".." in normalized_value
        ):
            raise InvalidAssetFieldError("Object key must be a safe relative storage key")
        object.__setattr__(self, "value", normalized_value)


class AssetStatus(StrEnum):
    """Lifecycle state of an asset and its derivative preview."""

    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
