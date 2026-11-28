"""Authorization and failure behavior at application boundaries."""

from typing import TYPE_CHECKING, cast
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import allure
import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.versions import Versions
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import (
    AssetSize,
    MimeType,
    ObjectKey,
    OriginalFilename,
    OwnerId,
)

if TYPE_CHECKING:
    from src.contexts.asset.application.authorization import AssetAuthorization
    from src.contexts.asset.application.contracts import (
        AssetRepository,
        ProcessingTaskPublisher,
    )
    from src.contexts.asset.application.storage import BinaryStorage

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Revision History"),
]


def workflow() -> tuple[Versions, Asset, Actor, Mock, Mock, Mock, Mock]:
    actor = Actor(uuid4(), frozenset({"assets:upload"}), "Editor")
    asset = Asset.register(
        owner_id=OwnerId(actor.id),
        original_filename=OriginalFilename("first.txt"),
        content_type=MimeType("text/plain"),
        size=AssetSize(1),
        object_key=ObjectKey("originals/first"),
    )
    asset.start_processing()
    asset.initialize_version()
    repository = Mock(
        get=AsyncMock(return_value=asset), stage=AsyncMock(), update=AsyncMock()
    )
    authorization = Mock(require_asset=AsyncMock())
    publisher = Mock(publish=AsyncMock())
    storage = Mock(put=AsyncMock())
    service = Versions(
        cast("AssetRepository", repository),
        cast("AssetAuthorization", authorization),
        cast("ProcessingTaskPublisher", publisher),
        cast("BinaryStorage", storage),
    )
    return service, asset, actor, repository, authorization, publisher, storage


async def test_viewer_cannot_store_or_schedule_a_new_revision() -> None:
    service, asset, actor, repository, authorization, publisher, storage = workflow()
    authorization.require_asset.side_effect = PermissionError("Viewer")

    with pytest.raises(PermissionError):
        await service.upload(actor, asset.id, "next.txt", "text/plain", b"new")

    storage.put.assert_not_awaited()
    repository.stage.assert_not_awaited()
    publisher.publish.assert_not_awaited()
    assert len(asset.versions) == 1


async def test_storage_failure_cannot_schedule_nonexistent_content() -> None:
    service, asset, actor, repository, _, publisher, storage = workflow()
    storage.put.side_effect = OSError("Unavailable")

    with pytest.raises(OSError, match="Unavailable"):
        await service.upload(actor, asset.id, "next.txt", "text/plain", b"new")

    repository.stage.assert_not_awaited()
    publisher.publish.assert_not_awaited()
    assert len(asset.versions) == 1


@pytest.mark.parametrize(
    ("content_type", "content"), [("text/plain", b""), ("application/unknown", b"new")]
)
async def test_invalid_revision_never_reaches_storage(
    content_type: str, content: bytes
) -> None:
    service, asset, actor, repository, _, publisher, storage = workflow()

    with pytest.raises(ValueError, match="Unsupported"):
        await service.upload(actor, asset.id, "next.txt", content_type, content)

    storage.put.assert_not_awaited()
    repository.stage.assert_not_awaited()
    publisher.publish.assert_not_awaited()


async def test_editor_schedules_the_exact_stored_revision() -> None:
    service, asset, actor, repository, authorization, publisher, storage = workflow()

    version = await service.upload(actor, asset.id, "next.txt", "text/plain", b"new")

    authorization.require_asset.assert_awaited_once_with(actor, asset, "assets:upload")
    storage.put.assert_awaited_once_with(version.object_key, b"new", "text/plain")
    repository.stage.assert_awaited_once_with(asset)
    publisher.publish.assert_awaited_once_with(
        asset_id=asset.id,
        version_id=version.id,
        object_key=version.object_key,
        content_type="text/plain",
    )
    assert version.number == 2
    assert asset.current_version_id == asset.id
