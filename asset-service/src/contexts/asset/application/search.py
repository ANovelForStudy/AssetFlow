"""Search private assets using a replaceable search projection."""

from typing import Protocol
from uuid import UUID

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.contracts import AssetRepository
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import OwnerId

MAX_PAGE_SIZE = 100
MAX_RESULTS = 10_000
MAX_QUERY_LENGTH = 200


class SearchUnavailableError(Exception):
    """The search projection is temporarily unavailable."""


class AssetSearch(Protocol):
    async def find_allowed(
        self, identifiers: list[UUID], text: str, limit: int, offset: int
    ) -> list[UUID]:
        """Filter by authoritative allowed identifiers before ranking and pagination."""
        ...

    async def find(
        self, owner_id: UUID, text: str, limit: int, offset: int
    ) -> list[UUID]:
        """Return matching identifiers within the authenticated owner's scope."""
        ...


class SearchAssets:
    def __init__(self, search: AssetSearch, repository: AssetRepository) -> None:
        self._search = search
        self._repository = repository

    async def execute(
        self, actor: Actor, text: str, limit: int, offset: int
    ) -> list[Asset]:
        actor.require("assets:read")
        if (
            not 1 <= limit <= MAX_PAGE_SIZE
            or offset < 0
            or offset + limit > MAX_RESULTS
            or len(text) > MAX_QUERY_LENGTH
        ):
            raise ValueError("Invalid search pagination or query")
        if not text:
            return list(
                await self._repository.list_by_owner(
                    OwnerId(actor.id),
                    limit=limit,
                    offset=offset,
                )
            )
        allowed = await self._repository.private_identifiers(actor.id)
        if len(allowed) > MAX_RESULTS:
            raise ValueError("Library exceeds the supported search window")
        identifiers = await self._search.find_allowed(allowed, text, limit, offset)
        return await self._repository.list_by_ids(actor.id, identifiers)
