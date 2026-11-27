"""Workflow that derives and stores an image preview."""

from src.application.dto import ProcessAssetMessage
from src.application.errors import (
    AssetRemovedError,
    OriginalMissingError,
    UnsupportedAssetError,
)
from src.application.ports import (
    MetadataExtractor,
    ObjectStorage,
    PreviewGenerator,
    ProcessingResults,
)

SUPPORTED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "application/pdf",
    "text/plain",
}


class ProcessAssetInteractor:
    """Read an original image, create a thumbnail, and report its location."""

    def __init__(
        self,
        storage: ObjectStorage,
        preview_generator: PreviewGenerator,
        asset_service_client: ProcessingResults,
        metadata_extractor: MetadataExtractor,
    ) -> None:
        self._storage = storage
        self._preview_generator = preview_generator
        self._asset_service_client = asset_service_client
        self._metadata_extractor = metadata_extractor

    def execute(self, message: ProcessAssetMessage) -> None:
        """Process a supported asset and publish its terminal callback result."""
        if message.version != 1:
            raise UnsupportedAssetError(f"Unsupported message version: {message.version}")
        if message.operation == "delete":
            self._storage.remove(message.object_key)
            self._storage.remove(
                f"previews/{message.version_id or message.asset_id}/thumbnail.webp"
            )
            return
        if message.operation != "process":
            raise UnsupportedAssetError("Unsupported operation")
        if message.content_type not in SUPPORTED_CONTENT_TYPES:
            raise UnsupportedAssetError(
                f"Unsupported content type: {message.content_type}"
            )

        try:
            original = self._storage.download(message.object_key)
        except OriginalMissingError:
            self._storage.remove(
                f"previews/{message.version_id or message.asset_id}/thumbnail.webp"
            )
            self._asset_service_client.mark_failed(
                asset_id=message.asset_id,
                version_id=message.version_id,
                processing_error="Original file is unavailable",
            )
            return
        thumbnail = (
            self._preview_generator.create_thumbnail(original)
            if message.content_type.startswith("image/")
            else self._preview_generator.document_thumbnail(message.content_type)
        )
        preview_key = f"previews/{message.version_id or message.asset_id}/thumbnail.webp"
        self._storage.upload(
            key=preview_key,
            data=thumbnail,
            content_type="image/webp",
        )
        try:
            self._asset_service_client.mark_ready(
                asset_id=message.asset_id,
                version_id=message.version_id,
                preview_object_key=preview_key,
                analysis=self._metadata_extractor.extract(original, message.content_type),
            )
        except AssetRemovedError:
            self._storage.remove(preview_key)
