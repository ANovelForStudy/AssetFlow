"""Only authorized owners can move private assets to the trash."""

from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import allure
import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.deletion import DeleteAsset
from src.contexts.asset.domain.entities import Asset
from src.contexts.collaboration.application.service import Collaboration

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Trash and Retention"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("owns", "permissions", "allowed"),
    [
        (True, frozenset({"assets:delete"}), True),
        (True, frozenset({"assets:read"}), False),
        (False, frozenset({"assets:delete"}), False),
        (False, frozenset({"assets:delete", "assets:manage"}), False),
    ],
)
async def test_deletion_requires_permission_and_ownership(
    *,
    owns: bool,
    permissions: frozenset[str],
    allowed: bool,
) -> None:
    owner, identifier = uuid4(), uuid4()
    asset = Mock(
        spec=Asset,
        id=identifier,
        owner_id=owner,
        deleted_at=None,
        current_version_id=None,
    )
    repository, publisher = AsyncMock(), AsyncMock()
    repository.get.return_value = asset
    actor = Actor(owner if owns else uuid4(), permissions)
    memberships = AsyncMock()
    memberships.asset_collection.return_value = None
    workflow = DeleteAsset(repository, Collaboration(memberships))

    if allowed:
        await workflow.execute(actor, identifier)
        repository.update.assert_awaited_once_with(asset)
        publisher.cleanup.assert_not_awaited()
    else:
        with pytest.raises(PermissionError):
            await workflow.execute(actor, identifier)
        repository.update.assert_not_awaited()
        publisher.cleanup.assert_not_awaited()
