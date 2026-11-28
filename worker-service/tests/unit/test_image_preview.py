"""Behavioral checks for image previews."""

from io import BytesIO

import allure
import pytest
from PIL import Image, UnidentifiedImageError

from src.infrastructure.image_preview_generator import ImagePreviewGenerator

pytestmark = [
    allure.epic("Asset Processing"),
    allure.feature("Preview Generation"),
]


@pytest.mark.parametrize("size", [(640, 320), (320, 640), (64, 64)])
def test_preview_preserves_aspect_ratio_without_upscaling(size: tuple[int, int]) -> None:
    source = BytesIO()
    with Image.new("RGB", size, "blue") as image:
        image.save(source, format="PNG")

    result = ImagePreviewGenerator().create_thumbnail(source.getvalue())

    with Image.open(BytesIO(result)) as preview:
        assert preview.format == "WEBP"
        assert max(preview.size) <= 320
        assert preview.width <= size[0]
        assert preview.height <= size[1]
        assert preview.width / preview.height == size[0] / size[1]


def test_invalid_image_cannot_produce_a_preview() -> None:
    generator = ImagePreviewGenerator()

    with pytest.raises(UnidentifiedImageError):
        generator.create_thumbnail(b"not an image")
