"""Ports consumed by asset interactors."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import AssetId, OwnerId


class AssetRepository(Protocol):
    """Persistence port for the asset aggregate."""

    async def private_identifiers(self, owner_id: UUID) -> list[UUID]:
        """Return a bounded allowlist excluding collection-owned files."""
        ...

    async def list_collection(
        self, collection_id: UUID, identifiers: list[UUID] | None, limit: int, offset: int
    ) -> list[Asset]:
        """Read assets in an already authorized collection, rechecking its bindings."""
        ...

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

    async def update(
        self,
        asset: Asset,
        *,
        analysis: Analysis | None = None,
        version_id: UUID | None = None,
    ) -> None:
        """Persist an existing asset after a state transition."""

    async def stage(self, asset: Asset) -> None:
        """Stage aggregate changes in the publisher's transaction."""
        ...

    async def trash(
        self, owner_id: UUID, collection_id: UUID | None, limit: int, offset: int
    ) -> list[Asset]:
        """List deleted assets in an authorized private or collection scope."""
        ...

    async def remove(self, asset: Asset) -> None:
        """Stage metadata removal in the current transaction."""

    async def list_by_ids(self, owner_id: UUID, identifiers: list[UUID]) -> list[Asset]:
        """Recheck ownership and existence for search results."""


class ProcessingTaskPublisher(Protocol):
    """Port for scheduling asynchronous processing of an asset."""

    async def publish(
        self,
        *,
        asset_id: UUID,
        object_key: str,
        content_type: str,
        version_id: UUID | None = None,
    ) -> None:
        """Publish a versioned processing task after metadata is committed."""

    async def cleanup(self, asset: Asset) -> None:
        """Commit metadata removal and durable binary cleanup together."""
