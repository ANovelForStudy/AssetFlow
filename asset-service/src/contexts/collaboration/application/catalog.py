"""Search a collection with a live SQL allowlist before Elasticsearch pagination."""

from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.contracts import AssetRepository
from src.contexts.asset.application.search import (
    MAX_PAGE_SIZE,
    MAX_QUERY_LENGTH,
    MAX_RESULTS,
    AssetSearch,
)
from src.contexts.asset.domain.entities import Asset
from src.contexts.collaboration.application.contracts import CollaborationRepository
from src.contexts.collaboration.application.service import Collaboration


class CollectionCatalog:
    def __init__(
        self,
        collaboration: Collaboration,
        memberships: CollaborationRepository,
        assets: AssetRepository,
        search: AssetSearch,
    ) -> None:
        self._collaboration = collaboration
        self._memberships = memberships
        self._assets = assets
        self._search = search

    async def execute(
        self, actor: Actor, collection_id: UUID, text: str, limit: int, offset: int
    ) -> list[Asset]:
        if (
            not 1 <= limit <= MAX_PAGE_SIZE
            or offset < 0
            or offset + limit > MAX_RESULTS
            or len(text) > MAX_QUERY_LENGTH
        ):
            raise ValueError("Invalid pagination or search")
        role = await self._collaboration.collection_role(actor, collection_id)
        role.require("assets:read")
        identifiers = await self._memberships.identifiers(collection_id)
        if len(identifiers) > MAX_RESULTS:
            raise ValueError("Collection exceeds the supported search window")
        if text:
            identifiers = await self._search.find_allowed(
                identifiers, text, limit, offset
            )
            return await self._assets.list_collection(
                collection_id, identifiers, limit, 0
            )
        return await self._assets.list_collection(collection_id, None, limit, offset)
