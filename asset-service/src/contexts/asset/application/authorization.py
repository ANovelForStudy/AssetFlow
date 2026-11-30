"""Resource authorization port shared by private and collaborative workflows."""

from typing import Protocol
from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.activity import AssetAction
from src.contexts.asset.domain.entities import Asset


class AssetAuthorization(Protocol):
    async def require_asset(self, actor: Actor, asset: Asset, permission: str) -> None:
        """Authorize against authoritative resource membership."""
        ...

    async def require_collection(self, actor: Actor, collection_id: UUID) -> None:
        """Require permission to upload into a collection."""
        ...

    async def require_recovery(self, actor: Actor, collection_id: UUID) -> None:
        """Require permission to inspect and recover a collection's trash."""
        ...

    async def bind(self, actor: Actor, asset_id: UUID, collection_id: UUID) -> None:
        """Stage collection ownership within the asset upload transaction."""
        ...

    async def record_asset_activity(
        self, actor: Actor, asset: Asset, action: AssetAction
    ) -> None:
        """Stage a workspace entry in the asset transaction, if applicable."""
        ...
