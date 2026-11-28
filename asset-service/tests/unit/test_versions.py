"""Content history and retention invariants independent of delivery adapters."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import allure
import pytest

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
]


def registered() -> Asset:
    asset = Asset.register(
        owner_id=OwnerId(uuid4()),
        original_filename=OriginalFilename("first.txt"),
        content_type=MimeType("text/plain"),
        size=AssetSize(5),
        object_key=ObjectKey(f"originals/{uuid4()}"),
    )
    asset.start_processing()
    asset.initialize_version("First uploader")
    asset.complete_version(asset.id, f"previews/{asset.id}/thumbnail.webp", None)
    return asset


def test_failed_upload_preserves_current_content() -> None:
    asset = registered()
    next_version = replace(
        asset.versions[0],
        id=uuid4(),
        number=2,
        object_key=f"originals/{uuid4()}",
        status=AssetStatus.PROCESSING,
        preview_object_key=None,
    )
    asset.append_version(next_version)

    asset.complete_version(next_version.id, None, "Invalid image")

    assert asset.current_version_id == asset.id
    assert asset.status is AssetStatus.READY
    assert asset.versions[-1].status is AssetStatus.FAILED


def test_late_older_result_cannot_replace_latest_ready_content() -> None:
    asset = registered()
    second = replace(
        asset.versions[0],
        id=uuid4(),
        number=2,
        status=AssetStatus.PROCESSING,
        preview_object_key=None,
    )
    third = replace(second, id=uuid4(), number=3)
    asset.append_version(second)
    asset.append_version(third)

    asset.complete_version(third.id, f"previews/{third.id}/thumbnail.webp", None)
    asset.complete_version(second.id, f"previews/{second.id}/thumbnail.webp", None)

    assert asset.current_version_id == third.id
    assert all(version.status is AssetStatus.READY for version in asset.versions)


def test_duplicate_result_cannot_reverse_a_terminal_outcome() -> None:
    asset = registered()

    asset.complete_version(asset.id, None, "Late failure")

    assert asset.status is AssetStatus.READY
    assert asset.versions[0].processing_error is None


def test_selecting_history_keeps_all_originals() -> None:
    asset = registered()
    second = replace(
        asset.versions[0], id=uuid4(), number=2, object_key=f"originals/{uuid4()}"
    )
    asset.append_version(second)
    asset.select_version(second.id)

    asset.select_version(asset.id)

    assert asset.object_key.value == asset.versions[0].object_key
    assert asset.versions[-1].object_key == second.object_key


@pytest.mark.parametrize("elapsed_days", [0, 29])
def test_recovery_preserves_every_version(elapsed_days: int) -> None:
    asset = registered()
    now = datetime.now(UTC)
    before = list(asset.versions)
    asset.discard(now)

    asset.restore(now + timedelta(days=elapsed_days))

    assert asset.deleted_at is None
    assert asset.purge_after is None
    assert asset.versions == before


@pytest.mark.parametrize("elapsed_days", [30, 31])
def test_expired_trash_cannot_be_restored(elapsed_days: int) -> None:
    asset = registered()
    now = datetime.now(UTC)
    asset.discard(now)

    with pytest.raises(ValueError, match="expired"):
        asset.restore(now + timedelta(days=elapsed_days))

    assert asset.deleted_at == now


def test_deleted_assets_reject_new_versions() -> None:
    asset = registered()
    asset.discard(datetime.now(UTC))

    with pytest.raises(ValueError, match="Restore"):
        asset.append_version(replace(asset.versions[0], id=uuid4(), number=2))


@pytest.mark.parametrize(("preview", "error"), [(None, None), ("preview", "failure")])
def test_ambiguous_processing_result_keeps_revision_pending(
    preview: str | None, error: str | None
) -> None:
    asset = registered()
    pending = replace(
        asset.versions[0],
        id=uuid4(),
        number=2,
        status=AssetStatus.PROCESSING,
        preview_object_key=None,
    )
    asset.append_version(pending)

    with pytest.raises(ValueError, match="Exactly one processing outcome"):
        asset.complete_version(pending.id, preview, error)

    assert asset.versions[-1] == pending
    assert asset.current_version_id == asset.id


@pytest.mark.parametrize(
    ("preview", "error", "status"),
    [
        ("previews/revision.webp", None, AssetStatus.READY),
        (None, "Unreadable original", AssetStatus.FAILED),
    ],
)
def test_revision_history_records_the_exact_processing_outcome(
    preview: str | None, error: str | None, status: AssetStatus
) -> None:
    asset = registered()
    pending = replace(
        asset.versions[0],
        id=uuid4(),
        number=2,
        status=AssetStatus.PROCESSING,
        preview_object_key=None,
    )
    asset.append_version(pending)

    asset.complete_version(pending.id, preview, error)

    completed = asset.versions[-1]
    assert completed.status is status
    assert completed.preview_object_key == preview
    assert completed.processing_error == error
