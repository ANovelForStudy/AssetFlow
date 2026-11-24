"""Remove authorized metadata and schedule retryable binary cleanup."""

from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.contracts import (
    AssetRepository,
    ProcessingTaskPublisher,
)
from src.contexts.asset.application.interactors import GetAssetInteractor


class DeleteAsset:
    def __init__(
        self,
        repository: AssetRepository,
        publisher: ProcessingTaskPublisher,
        authorization: AssetAuthorization,
    ) -> None:
        self._repository = repository
        self._publisher = publisher
        self._authorization = authorization

    async def execute(self, actor: Actor, asset_id: UUID) -> None:
        asset = await GetAssetInteractor(self._repository).execute(asset_id)
        await self._authorization.require_asset(actor, asset, "assets:delete")
        await self._repository.remove(asset)
        await self._publisher.cleanup(asset)
