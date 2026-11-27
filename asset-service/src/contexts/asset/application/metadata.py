"""Read analysis through a port after canonical asset authorization."""

from typing import Protocol
from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.contracts import AssetRepository
from src.contexts.asset.application.interactors import GetAssetInteractor


class MetadataUnavailableError(Exception):
    """The document store is temporarily unavailable."""


class MetadataReader(Protocol):
    async def get(self, asset_id: UUID) -> Analysis | None:
        """Return an analysis document, or None while its projection is pending."""
        ...


class ReadMetadata:
    def __init__(
        self,
        repository: AssetRepository,
        reader: MetadataReader,
        authorization: AssetAuthorization,
    ) -> None:
        self._repository = repository
        self._reader = reader
        self._authorization = authorization

    async def execute(
        self, actor: Actor, asset_id: UUID, version_id: UUID | None = None
    ) -> Analysis | None:
        asset = await GetAssetInteractor(self._repository).execute(asset_id)
        await self._authorization.require_asset(actor, asset, "assets:read")
        if version_id is not None:
            asset.version(version_id)
        return await self._reader.get(version_id or asset.current_version_id or asset_id)
