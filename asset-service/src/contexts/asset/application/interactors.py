"""Application workflows for registering and reading assets."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.activity import AssetAction
from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.contracts import (
    AssetRepository,
    ProcessingTaskPublisher,
)
from src.contexts.asset.application.errors import AssetNotFoundError
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import (
    AssetId,
    AssetSize,
    MimeType,
    ObjectKey,
    OriginalFilename,
    OwnerId,
)

MAX_PAGE_SIZE = 100


@dataclass(frozen=True, slots=True)
class RegisterAssetCommand:
    """Input required after an original object has been saved to binary storage."""

    owner_id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    object_key: str
    collection_id: UUID | None = None
    actor: Actor | None = None


@dataclass(frozen=True, slots=True)
class ListOwnerAssetsQuery:
    """Pagination input for an owner's asset catalogue."""

    owner_id: UUID
    limit: int = 50
    offset: int = 0


@dataclass(frozen=True, slots=True)
class RecordProcessingResultCommand:
    """Result sent by the worker after processing one asset."""

    asset_id: UUID
    status: str
    version_id: UUID | None = None
    preview_object_key: str | None = None
    processing_error: str | None = None
    analysis: Analysis | None = None


class RegisterAssetInteractor:
    """Register metadata for an object that was successfully uploaded."""

    def __init__(
        self,
        repository: AssetRepository,
        task_publisher: ProcessingTaskPublisher,
        authorization: AssetAuthorization,
    ) -> None:
        self._repository = repository
        self._task_publisher = task_publisher
        self._authorization = authorization

    async def execute(self, command: RegisterAssetCommand) -> Asset:
        """Build and persist the initial asset aggregate."""
        asset = Asset.register(
            owner_id=OwnerId(command.owner_id),
            original_filename=OriginalFilename(command.original_filename),
            content_type=MimeType(command.content_type),
            size=AssetSize(command.size_bytes),
            object_key=ObjectKey(command.object_key),
        )
        asset.start_processing()
        asset.initialize_version(command.actor.display_name if command.actor else "")
        await self._repository.add(asset)
        if command.collection_id is not None:
            if command.actor is None:
                raise PermissionError("Collection upload requires an actor")
            await self._authorization.bind(command.actor, asset.id, command.collection_id)
            await self._authorization.record_asset_activity(
                command.actor, asset, AssetAction.UPLOADED
            )
        await self._task_publisher.publish(
            asset_id=asset.id,
            object_key=asset.object_key.value,
            content_type=asset.content_type.value,
        )
        return asset


class GetAssetInteractor:
    """Load an asset by its public identifier."""

    def __init__(self, repository: AssetRepository) -> None:
        self._repository = repository

    async def execute(self, asset_id: UUID) -> Asset:
        """Return the asset or make the absence explicit to the caller."""
        asset = await self._repository.get(AssetId(asset_id))
        if asset is None or asset.deleted_at is not None:
            raise AssetNotFoundError(f"Asset {asset_id} was not found")
        return asset


class ListOwnerAssetsInteractor:
    """Return one validated page of an owner's asset catalogue."""

    def __init__(self, repository: AssetRepository) -> None:
        self._repository = repository

    async def execute(self, query: ListOwnerAssetsQuery) -> Sequence[Asset]:
        """Load an owner's assets ordered by newest registration first."""
        if not 1 <= query.limit <= MAX_PAGE_SIZE:
            raise ValueError(f"limit must be between 1 and {MAX_PAGE_SIZE}")
        if query.offset < 0:
            raise ValueError("offset must be non-negative")
        return await self._repository.list_by_owner(
            OwnerId(query.owner_id),
            limit=query.limit,
            offset=query.offset,
        )


class RecordProcessingResultInteractor:
    """Apply an idempotent worker processing result to asset metadata."""

    def __init__(self, repository: AssetRepository) -> None:
        self._repository = repository

    async def execute(self, command: RecordProcessingResultCommand) -> Asset:
        """Store the worker's terminal result without giving it database access."""
        asset = await self._repository.get(AssetId(command.asset_id))
        if asset is None:
            raise AssetNotFoundError(f"Asset {command.asset_id} was not found")

        asset.initialize_version()
        identifier = command.version_id or command.asset_id
        version = asset.version(identifier)
        if version.status.value in {"ready", "failed"}:
            return asset
        if command.analysis is not None and (
            command.status != "ready"
            or command.analysis.media_type != version.content_type
            or command.analysis.size_bytes != version.size_bytes
        ):
            raise ValueError("Analysis does not match the version")
        if command.status not in {"ready", "failed"}:
            raise ValueError("Invalid processing status")
        if command.status == "ready" and command.preview_object_key is None:
            raise ValueError("Preview is required")
        if command.status == "failed" and (
            command.processing_error is None or not command.processing_error.strip()
        ):
            raise ValueError("Failure reason is required")
        asset.complete_version(
            identifier, command.preview_object_key, command.processing_error
        )
        await self._repository.update(
            asset, analysis=command.analysis, version_id=identifier
        )
        return asset
