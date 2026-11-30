"""Move authorized assets to recoverable trash."""

from datetime import UTC, datetime
from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.activity import AssetAction
from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.contracts import (
    AssetRepository,
)
from src.contexts.asset.application.interactors import GetAssetInteractor


class DeleteAsset:
    def __init__(
        self,
        repository: AssetRepository,
        authorization: AssetAuthorization,
    ) -> None:
        self._repository = repository
        self._authorization = authorization

    async def execute(self, actor: Actor, asset_id: UUID) -> None:
        asset = await GetAssetInteractor(self._repository).execute(asset_id)
        await self._authorization.require_asset(actor, asset, "assets:delete")
        asset.discard(datetime.now(UTC))
        await self._authorization.record_asset_activity(actor, asset, AssetAction.TRASHED)
        await self._repository.update(asset)
