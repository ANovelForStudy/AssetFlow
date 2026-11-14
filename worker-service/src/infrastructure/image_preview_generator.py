"""Pillow adapter generating compact WebP image thumbnails."""

from io import BytesIO

from PIL import Image, ImageDraw, ImageOps

THUMBNAIL_SIZE = (320, 320)
MAX_PIXELS = 25_000_000


class ImagePreviewGenerator:
    """Produce a bounded WebP preview while preserving the source aspect ratio."""

    def create_thumbnail(self, source: bytes) -> bytes:
        """Create a WebP thumbnail from one valid image payload."""
        with Image.open(BytesIO(source)) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("Image exceeds the pixel budget")
            oriented = ImageOps.exif_transpose(image)
            oriented.thumbnail(THUMBNAIL_SIZE)
            converted_image = oriented.convert("RGB")
            output = BytesIO()
            converted_image.save(output, format="WEBP", quality=85, method=6)
            return output.getvalue()

    def document_thumbnail(self, content_type: str) -> bytes:
        """Represent document format without executing or rendering active content."""
        with Image.new("RGB", THUMBNAIL_SIZE, "#eef2ff") as image:
            drawing = ImageDraw.Draw(image)
            drawing.rounded_rectangle((90, 60, 230, 260), radius=10, fill="white")
            drawing.text(
                (125, 145),
                "PDF" if content_type == "application/pdf" else "TEXT",
                fill="#4338ca",
                font_size=24,
            )
            output = BytesIO()
            image.save(output, format="WEBP", quality=85)
            return output.getvalue()
