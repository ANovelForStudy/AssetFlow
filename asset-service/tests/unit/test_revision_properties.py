"""Generated processing orders and exact retention boundaries."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

import allure
import pytest
from hypothesis import (
    given,
    strategies as st,
)

from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import (
    AssetSize,
    AssetStatus,
    MimeType,
    ObjectKey,
    OriginalFilename,
    OwnerId,
)

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Revision History"),
    pytest.mark.property,
    pytest.mark.regression,
]


def registered() -> Asset:
    asset = Asset.register(
        owner_id=OwnerId(UUID(int=1)),
        original_filename=OriginalFilename("original.txt"),
        content_type=MimeType("text/plain"),
        size=AssetSize(1),
        object_key=ObjectKey("originals/first"),
    )
    asset.start_processing()
    asset.initialize_version()
    return asset


@given(order=st.permutations((0, 1, 2, 3)))
def test_latest_successful_revision_wins_in_any_delivery_order(
    order: list[int],
) -> None:
    asset = registered()
    for number in range(2, 5):
        asset.append_version(
            replace(asset.versions[0], id=UUID(int=number), number=number)
        )
    identifiers = [version.id for version in asset.versions]

    for index in order:
        asset.complete_version(identifiers[index], f"previews/{index}", None)

    assert asset.current_version_id == identifiers[-1]
    assert all(version.status is AssetStatus.READY for version in asset.versions)


@given(seconds=st.integers(min_value=0, max_value=30 * 86_400 - 1))
def test_repeated_discard_never_extends_retention(seconds: int) -> None:
    asset = registered()
    now = datetime(2026, 1, 1, tzinfo=UTC)
    asset.discard(now)

    asset.discard(now + timedelta(seconds=seconds))

    assert asset.deleted_at == now
    assert asset.purge_after == now + timedelta(days=30)


@given(success=st.booleans(), repeats=st.integers(min_value=1, max_value=20))
def test_terminal_result_survives_conflicting_duplicate_deliveries(
    *,
    success: bool,
    repeats: int,
) -> None:
    asset = registered()
    asset.complete_version(
        asset.id, "preview" if success else None, None if success else "bad"
    )
    expected = asset.versions[0]

    for _ in range(repeats):
        asset.complete_version(
            asset.id, None if success else "preview", "late" if success else None
        )

    assert asset.versions[0] == expected
