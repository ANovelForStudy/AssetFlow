"""Deletion remains safe when processing and cleanup deliveries overlap."""

from unittest.mock import Mock, call

import allure
import pytest

from src.application.dto import ProcessAssetMessage
from src.application.errors import AssetRemovedError, OriginalMissingError
from src.application.process_asset_interactor import ProcessAssetInteractor

pytestmark = [
    allure.epic("Asset Processing"),
    allure.feature("Object Cleanup"),
]


def test_delete_removes_original_and_preview_without_processing() -> None:
    storage, generator, results = Mock(), Mock(), Mock()
    message = ProcessAssetMessage(
        version=1,
        asset_id="asset",
        object_key="original",
        content_type="text/plain",
        operation="delete",
    )

    ProcessAssetInteractor(storage, generator, results, Mock()).execute(message)

    assert storage.remove.call_args_list == [
        call("original"),
        call("previews/asset/thumbnail.webp"),
    ]
    storage.download.assert_not_called()
    results.mark_ready.assert_not_called()


def test_inflight_preview_is_removed_when_asset_has_been_deleted() -> None:
    storage, generator, results = Mock(), Mock(), Mock()
    results.mark_ready.side_effect = AssetRemovedError
    message = ProcessAssetMessage(
        version=1, asset_id="asset", object_key="original", content_type="text/plain"
    )

    ProcessAssetInteractor(storage, generator, results, Mock()).execute(message)

    storage.upload.assert_called_once()
    storage.remove.assert_called_once_with("previews/asset/thumbnail.webp")


@pytest.mark.parametrize("attempt", [1, 2])
def test_missing_original_cleans_up_preview_idempotently(attempt: int) -> None:
    storage, generator, results = Mock(), Mock(), Mock()
    storage.download.side_effect = OriginalMissingError
    message = ProcessAssetMessage(
        version=1, asset_id="asset", object_key="original", content_type="text/plain"
    )
    interactor = ProcessAssetInteractor(storage, generator, results, Mock())

    for _ in range(attempt):
        interactor.execute(message)

    assert (
        storage.remove.call_args_list
        == [
            call("previews/asset/thumbnail.webp"),
        ]
        * attempt
    )
    storage.upload.assert_not_called()
