"""Extract bounded technical properties from supported originals."""

import hashlib
from io import BytesIO

from PIL import Image

from src.application.analysis import Analysis, ImageAnalysis, TextAnalysis


class MetadataExtractor:
    """Derive technical metadata without retaining sensitive EXIF or file text."""

    def extract(self, source: bytes, media_type: str) -> Analysis:
        image_data = None
        text_data = None
        if media_type.startswith("image/"):
            with Image.open(BytesIO(source)) as image:
                image_data = ImageAnalysis(
                    width=image.width,
                    height=image.height,
                    format=image.format or "unknown",
                    mode=image.mode,
                )
        elif media_type == "text/plain":
            decoded = source.decode("utf-8", errors="replace")
            text_data = TextAnalysis(
                characters=len(decoded), lines=len(decoded.splitlines())
            )
        return Analysis(
            sha256=hashlib.sha256(source).hexdigest(),
            size_bytes=len(source),
            media_type=media_type,
            image=image_data,
            text=text_data,
        )
