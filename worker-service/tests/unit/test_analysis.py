"""Technical extraction preserves privacy and reports the original byte identity."""

import hashlib
from io import BytesIO

import allure
import pytest
from PIL import Image

from src.infrastructure.analysis import MetadataExtractor

pytestmark = [
    allure.epic("Asset Processing"),
    allure.feature("Metadata Extraction"),
]


@pytest.mark.parametrize("source", [b"hello\nworld", "Привет\n".encode(), b"\xff"])
def test_text_analysis_counts_decoded_characters_without_storing_content(
    source: bytes,
) -> None:
    extractor = MetadataExtractor()

    analysis = extractor.extract(source, "text/plain")

    assert analysis.sha256 == hashlib.sha256(source).hexdigest()
    assert analysis.size_bytes == len(source)
    assert analysis.text is not None
    assert analysis.text.characters == len(source.decode("utf-8", errors="replace"))
    assert analysis.image is None


def test_image_analysis_reports_original_dimensions() -> None:
    buffer = BytesIO()
    Image.new("RGB", (32, 16)).save(buffer, format="PNG")

    analysis = MetadataExtractor().extract(buffer.getvalue(), "image/png")

    assert analysis.image is not None
    assert (analysis.image.width, analysis.image.height) == (32, 16)
    assert analysis.image.format == "PNG"
    assert analysis.text is None
