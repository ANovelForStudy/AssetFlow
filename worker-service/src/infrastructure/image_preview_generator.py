"""Pillow adapter generating compact WebP image thumbnails."""

from io import BytesIO

from PIL import Image

THUMBNAIL_SIZE = (320, 320)


class ImagePreviewGenerator:
    """Produce a bounded WebP preview while preserving the source aspect ratio."""

    def create_thumbnail(self, source: bytes) -> bytes:
        """Create a WebP thumbnail from one valid image payload."""
        with Image.open(BytesIO(source)) as image:
            image.thumbnail(THUMBNAIL_SIZE)
            converted_image = image.convert("RGB")
            output = BytesIO()
            converted_image.save(output, format="WEBP", quality=85, method=6)
            return output.getvalue()
