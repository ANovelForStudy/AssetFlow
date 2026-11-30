"""Recovery and explicit permanent removal of whole asset histories."""

from datetime import UTC, datetime
from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.activity import AssetAction
from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.contracts import (
    AssetRepository,
    ProcessingTaskPublisher,
)
from src.contexts.asset.application.errors import AssetNotFoundError
from src.contexts.asset.application.interactors import MAX_PAGE_SIZE
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import AssetId


class Trash:
    """Keep recovery authorization independent from permission to discard files."""

    def __init__(
        self,
        repository: AssetRepository,
        authorization: AssetAuthorization,
        publisher: ProcessingTaskPublisher,
    ) -> None:
        self._repository = repository
        self._authorization = authorization
        self._publisher = publisher

    async def listing(
        self, actor: Actor, collection_id: UUID | None, limit: int, offset: int
    ) -> list[Asset]:
        """Expose a bounded trash page only to actors able to recover its scope."""
        if not 1 <= limit <= MAX_PAGE_SIZE or offset < 0:
            raise ValueError("Invalid pagination")
        if collection_id is None:
            actor.require("assets:delete")
        else:
            await self._authorization.require_recovery(actor, collection_id)
        return await self._repository.trash(actor.id, collection_id, limit, offset)

    async def _get(self, actor: Actor, asset_id: UUID, permission: str) -> Asset:
        asset = await self._repository.get(AssetId(asset_id))
        if asset is None or asset.deleted_at is None:
            raise AssetNotFoundError("Deleted asset unavailable")
        await self._authorization.require_asset(actor, asset, permission)
        return asset

    async def restore(self, actor: Actor, asset_id: UUID) -> None:
        """Restore all revisions before their retention deadline."""
        asset = await self._get(actor, asset_id, "assets:restore")
        asset.restore(datetime.now(UTC))
        await self._authorization.record_asset_activity(
            actor, asset, AssetAction.RESTORED
        )
        await self._repository.update(asset)

    async def purge(self, actor: Actor, asset_id: UUID) -> None:
        """Atomically remove metadata and schedule cleanup of every retained revision."""
        asset = await self._get(actor, asset_id, "assets:purge")
        await self._authorization.record_asset_activity(actor, asset, AssetAction.PURGED)
        await self._repository.remove(asset)
        await self._publisher.cleanup(asset)
