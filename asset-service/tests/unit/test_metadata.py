"""Document reads cannot bypass the authoritative asset ownership boundary."""

from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import allure
import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.errors import AssetNotFoundError
from src.contexts.asset.application.metadata import ReadMetadata
from src.contexts.asset.domain.entities import Asset
from src.contexts.collaboration.application.service import Collaboration

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Asset Metadata"),
]


@pytest.mark.parametrize("owns", [True, False])
async def test_metadata_requires_asset_access(*, owns: bool) -> None:
    owner, identifier = uuid4(), uuid4()
    repository, reader = AsyncMock(), AsyncMock()
    repository.get.return_value = Mock(
        spec=Asset,
        id=identifier,
        owner_id=owner,
        deleted_at=None,
        current_version_id=None,
    )
    actor = Actor(owner if owns else uuid4(), frozenset({"assets:read"}))
    memberships = AsyncMock()
    memberships.asset_collection.return_value = None
    workflow = ReadMetadata(repository, reader, Collaboration(memberships))

    if owns:
        await workflow.execute(actor, identifier)
        reader.get.assert_awaited_once_with(identifier)
    else:
        with pytest.raises(PermissionError):
            await workflow.execute(actor, identifier)
        reader.get.assert_not_awaited()


async def test_deleted_asset_metadata_is_inaccessible_before_mongo_cleanup() -> None:
    repository, reader = AsyncMock(), AsyncMock()
    repository.get.return_value = None
    actor = Actor(uuid4(), frozenset({"assets:read", "assets:manage"}))

    with pytest.raises(AssetNotFoundError):
        await ReadMetadata(repository, reader, AsyncMock()).execute(actor, uuid4())

    reader.get.assert_not_awaited()
