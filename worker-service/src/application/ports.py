"""External capabilities required by the processing use case."""

from typing import Protocol

from src.application.analysis import Analysis


class MetadataExtractor(Protocol):
    def extract(self, source: bytes, media_type: str) -> Analysis:
        """Extract technical metadata without accessing another service's database."""
        ...


class ObjectStorage(Protocol):
    """Read original objects and persist deterministic processing outputs."""

    def remove(self, key: str) -> None:
        """Delete an object idempotently."""
        ...

    def download(self, key: str) -> bytes:
        """Read an original object."""
        ...

    def upload(self, *, key: str, data: bytes, content_type: str) -> None:
        """Persist a generated object."""
        ...


class PreviewGenerator(Protocol):
    """Produce a bounded preview from an original image."""

    def create_thumbnail(self, source: bytes) -> bytes:
        """Return a WebP thumbnail."""
        ...

    def document_thumbnail(self, content_type: str) -> bytes:
        """Return a format-identifying preview for a non-image document."""
        ...


class ProcessingResults(Protocol):
    """Report processing outcomes to the asset owner service."""

    def mark_ready(
        self,
        *,
        asset_id: str,
        preview_object_key: str,
        analysis: Analysis | None = None,
        version_id: str | None = None,
    ) -> None:
        """Record a successful result idempotently."""
        ...

    def mark_failed(
        self, *, asset_id: str, processing_error: str, version_id: str | None = None
    ) -> None:
        """Record a terminal processing failure idempotently."""
        ...
