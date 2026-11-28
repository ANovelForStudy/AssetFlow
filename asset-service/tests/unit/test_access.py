"""Resource authorization combines capabilities with ownership."""

from uuid import uuid4

import allure
import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import (
    AssetSize,
    MimeType,
    ObjectKey,
    OriginalFilename,
    OwnerId,
)

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Asset Authorization"),
]


@pytest.mark.parametrize(
    ("owns_asset", "permissions", "allowed"),
    [
        (True, frozenset({"assets:read"}), True),
        (True, frozenset(), False),
        (False, frozenset({"assets:read"}), False),
        (False, frozenset({"assets:manage"}), False),
        (False, frozenset({"assets:read", "assets:manage"}), False),
    ],
)
def test_read_access_requires_permission_and_ownership(
    *,
    owns_asset: bool,
    permissions: frozenset[str],
    allowed: bool,
) -> None:
    owner_id = uuid4()
    asset = Asset.register(
        owner_id=OwnerId(owner_id),
        original_filename=OriginalFilename("file.txt"),
        content_type=MimeType("text/plain"),
        size=AssetSize(10),
        object_key=ObjectKey("originals/file"),
    )
    actor = Actor(owner_id if owns_asset else uuid4(), permissions)

    if allowed:
        actor.require_asset(asset, "assets:read")
    else:
        with pytest.raises(PermissionError):
            actor.require_asset(asset, "assets:read")
