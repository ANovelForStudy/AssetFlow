"""Reject corrupt or incompatible worker analysis before persistence."""

import allure
import pytest

from src.contexts.asset.application.analysis import Analysis, ImageAnalysis, TextAnalysis

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Asset Metadata"),
]


@pytest.mark.parametrize("digest", ["", "not-a-hash", "a" * 63, "G" * 64])
def test_invalid_digest_is_rejected(digest: str) -> None:
    with pytest.raises(ValueError, match="digest"):
        Analysis(sha256=digest, size_bytes=12, media_type="text/plain")


@pytest.mark.parametrize("size", [0, -1, 20 * 1_024 * 1_024 + 1])
def test_analysis_rejects_invalid_original_size(size: int) -> None:
    with pytest.raises(ValueError, match="byte count"):
        Analysis(sha256="a" * 64, size_bytes=size, media_type="text/plain")


def test_image_analysis_cannot_be_attached_to_text() -> None:
    image = ImageAnalysis(width=1, height=1, format="PNG", mode="RGB")

    with pytest.raises(ValueError, match="media type"):
        Analysis(sha256="a" * 64, size_bytes=12, media_type="text/plain", image=image)


def test_character_count_cannot_exceed_original_size() -> None:
    text = TextAnalysis(characters=100, lines=1)

    with pytest.raises(ValueError, match="original"):
        Analysis(sha256="a" * 64, size_bytes=12, media_type="text/plain", text=text)
