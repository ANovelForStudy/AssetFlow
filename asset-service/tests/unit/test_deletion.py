"""Only authorized owners or managers can schedule permanent deletion."""

from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.deletion import DeleteAsset
from src.contexts.asset.domain.entities import Asset


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("owns", "permissions", "allowed"),
    [
        (True, frozenset({"assets:delete"}), True),
        (True, frozenset({"assets:read"}), False),
        (False, frozenset({"assets:delete"}), False),
        (False, frozenset({"assets:delete", "assets:manage"}), True),
    ],
)
async def test_deletion_requires_permission_and_ownership_or_management(
    *,
    owns: bool,
    permissions: frozenset[str],
    allowed: bool,
) -> None:
    owner, identifier = uuid4(), uuid4()
    asset = Mock(spec=Asset, owner_id=owner)
    repository, publisher = AsyncMock(), AsyncMock()
    repository.get.return_value = asset
    actor = Actor(owner if owns else uuid4(), permissions)
    workflow = DeleteAsset(repository, publisher)

    if allowed:
        await workflow.execute(actor, identifier)
        repository.remove.assert_awaited_once_with(asset)
        publisher.cleanup.assert_awaited_once_with(asset)
    else:
        with pytest.raises(PermissionError):
            await workflow.execute(actor, identifier)
        repository.remove.assert_not_awaited()
        publisher.cleanup.assert_not_awaited()
