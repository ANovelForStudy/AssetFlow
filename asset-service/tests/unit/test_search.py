"""Search never trusts projected identifiers as an authorization decision."""

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock
from uuid import uuid4

import allure
import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.search import SearchAssets

if TYPE_CHECKING:
    from src.contexts.asset.domain.entities import Asset

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Asset Search"),
]


@pytest.mark.asyncio
async def test_search_rechecks_results_against_owner_in_database() -> None:
    actor = Actor(uuid4(), frozenset({"assets:read"}))
    identifiers = [uuid4()]
    search = AsyncMock()
    repository = AsyncMock()
    search.find_allowed.return_value = identifiers
    repository.private_identifiers.return_value = identifiers
    authorised_assets: list[Asset] = []
    repository.list_by_ids.return_value = authorised_assets

    result = await SearchAssets(search, repository).execute(actor, "invoice", 10, 0)

    search.find_allowed.assert_awaited_once_with(identifiers, "invoice", 10, 0)
    repository.list_by_ids.assert_awaited_once_with(actor.id, identifiers)
    assert result == []


@pytest.mark.asyncio
async def test_unfiltered_library_does_not_require_search_engine() -> None:
    search, repository = AsyncMock(), AsyncMock()
    repository.list_by_owner.return_value = ()
    actor = Actor(uuid4(), frozenset({"assets:read"}))

    await SearchAssets(search, repository).execute(actor, "", 10, 0)

    search.find.assert_not_awaited()
    repository.list_by_owner.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("limit", "offset", "text"),
    [
        (0, 0, "a"),
        (101, 0, "a"),
        (10, -1, "a"),
        (100, 9_950, "a"),
        (10, 0, "a" * 201),
    ],
)
async def test_invalid_search_window_is_rejected(
    limit: int, offset: int, text: str
) -> None:
    search, repository = AsyncMock(), AsyncMock()
    actor = Actor(uuid4(), frozenset({"assets:read"}))

    with pytest.raises(ValueError, match="Invalid search"):
        await SearchAssets(search, repository).execute(actor, text, limit, offset)

    search.find.assert_not_awaited()
