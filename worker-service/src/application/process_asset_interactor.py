"""Workflow that derives and stores an image preview."""

from src.application.dto import ProcessAssetMessage
from src.application.errors import UnsupportedAssetError
from src.application.ports import ObjectStorage, PreviewGenerator, ProcessingResults


class ProcessAssetInteractor:
    """Read an original image, create a thumbnail, and report its location."""

    def __init__(
        self,
        storage: ObjectStorage,
        preview_generator: PreviewGenerator,
        asset_service_client: ProcessingResults,
    ) -> None:
        self._storage = storage
        self._preview_generator = preview_generator
        self._asset_service_client = asset_service_client

    def execute(self, message: ProcessAssetMessage) -> None:
        """Process a supported asset and publish its terminal callback result."""
        if message.version != 1:
            raise UnsupportedAssetError(f"Unsupported message version: {message.version}")
        if not message.content_type.startswith("image/"):
            raise UnsupportedAssetError(
                f"Unsupported content type: {message.content_type}"
            )

        original = self._storage.download(message.object_key)
        thumbnail = self._preview_generator.create_thumbnail(original)
        preview_key = f"previews/{message.asset_id}/thumbnail.webp"
        self._storage.upload(
            key=preview_key,
            data=thumbnail,
            content_type="image/webp",
        )
        self._asset_service_client.mark_ready(
            asset_id=message.asset_id,
            preview_object_key=preview_key,
        )
