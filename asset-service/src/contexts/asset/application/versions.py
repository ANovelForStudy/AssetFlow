"""Version upload and selection inside the locked asset aggregate."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.contracts import (
    AssetRepository,
    ProcessingTaskPublisher,
)
from src.contexts.asset.application.interactors import MAX_PAGE_SIZE, GetAssetInteractor
from src.contexts.asset.application.storage import BinaryStorage
from src.contexts.asset.application.upload import CONTENT_TYPES, MAX_UPLOAD_BYTES
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import OriginalFilename
from src.contexts.asset.domain.version import Version


class Versions:
    """Coordinate content changes without exposing storage keys as user input."""

    def __init__(
        self,
        repository: AssetRepository,
        authorization: AssetAuthorization,
        publisher: ProcessingTaskPublisher,
        storage: BinaryStorage,
    ) -> None:
        self._repository = repository
        self._authorization = authorization
        self._publisher = publisher
        self._storage = storage

    async def listing(
        self, actor: Actor, asset_id: UUID, limit: int, offset: int
    ) -> list[Version]:
        """List newest revisions with their uploader and processing outcome."""
        if not 1 <= limit <= MAX_PAGE_SIZE or offset < 0:
            raise ValueError("Invalid pagination")
        asset = await GetAssetInteractor(self._repository).execute(asset_id)
        await self._authorization.require_asset(actor, asset, "assets:read")
        return list(reversed(asset.versions))[offset : offset + limit]

    async def select(self, actor: Actor, asset_id: UUID, version_id: UUID) -> Asset:
        """Select an existing ready revision without copying or reprocessing bytes."""
        asset = await GetAssetInteractor(self._repository).execute(asset_id)
        await self._authorization.require_asset(actor, asset, "assets:upload")
        asset.select_version(version_id)
        await self._repository.update(asset)
        return asset

    async def upload(
        self,
        actor: Actor,
        asset_id: UUID,
        filename: str,
        content_type: str,
        content: bytes,
    ) -> Version:
        """Serialize revision numbering and commit the processing intent atomically."""
        asset = await GetAssetInteractor(self._repository).execute(asset_id)
        await self._authorization.require_asset(actor, asset, "assets:upload")
        OriginalFilename(filename)
        if content_type not in CONTENT_TYPES or not 0 < len(content) <= MAX_UPLOAD_BYTES:
            raise ValueError("Unsupported type or invalid file size")
        identifier = uuid4()
        version = Version(
            id=identifier,
            number=len(asset.versions) + 1,
            uploader_id=actor.id,
            uploader_name=actor.display_name,
            filename=filename,
            content_type=content_type,
            size_bytes=len(content),
            object_key=f"originals/{actor.id}/{identifier}",
            created_at=datetime.now(UTC),
        )
        await self._storage.put(version.object_key, content, content_type)
        asset.append_version(version)
        await self._repository.stage(asset)
        await self._publisher.publish(
            asset_id=asset.id,
            version_id=identifier,
            object_key=version.object_key,
            content_type=content_type,
        )
        return version
