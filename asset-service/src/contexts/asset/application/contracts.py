"""Ports consumed by asset interactors."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import AssetId, OwnerId


class AssetRepository(Protocol):
    """Persistence port for the asset aggregate."""

    async def add(self, asset: Asset) -> None:
        """Persist a newly registered asset."""

    async def get(self, asset_id: AssetId) -> Asset | None:
        """Find one asset by identifier."""

    async def list_by_owner(
        self,
        owner_id: OwnerId,
        *,
        limit: int,
        offset: int,
    ) -> Sequence[Asset]:
        """List a page of assets owned by one user."""

    async def update(self, asset: Asset) -> None:
        """Persist an existing asset after a state transition."""


class ProcessingTaskPublisher(Protocol):
    """Port for scheduling asynchronous processing of an asset."""

    async def publish(
        self,
        *,
        asset_id: UUID,
        object_key: str,
        content_type: str,
    ) -> None:
        """Publish a versioned processing task after metadata is committed."""
