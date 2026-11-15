"""Versioned, typed analysis contract shared through HTTP, not database access."""

import re
from dataclasses import dataclass

MAX_ANALYSIS_BYTES = 20 * 1_024 * 1_024
MAX_LABEL_LENGTH = 32


@dataclass(frozen=True, slots=True, kw_only=True)
class ImageAnalysis:
    """Image properties without private EXIF location data."""

    width: int
    height: int
    format: str
    mode: str

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Image dimensions must be positive")
        if (
            not self.format
            or not self.mode
            or max(len(self.format), len(self.mode)) > MAX_LABEL_LENGTH
        ):
            raise ValueError("Image labels must be short and nonempty")


@dataclass(frozen=True, slots=True, kw_only=True)
class TextAnalysis:
    """Statistics for UTF-8 text without storing document contents."""

    characters: int
    lines: int

    def __post_init__(self) -> None:
        if self.characters < 0 or not 0 <= self.lines <= self.characters:
            raise ValueError("Invalid text statistics")


@dataclass(frozen=True, slots=True, kw_only=True)
class Analysis:
    """Immutable processing result with explicit schema and processor versions."""

    sha256: str
    size_bytes: int
    media_type: str
    schema_version: int = 1
    processor_version: str = "1"
    image: ImageAnalysis | None = None
    text: TextAnalysis | None = None

    def __post_init__(self) -> None:
        if re.fullmatch(r"[0-9a-f]{64}", self.sha256) is None:
            raise ValueError("Invalid SHA-256 digest")
        if not 1 <= self.size_bytes <= MAX_ANALYSIS_BYTES:
            raise ValueError("Invalid original byte count")
        if self.schema_version != 1 or self.processor_version != "1":
            raise ValueError("Unsupported analysis contract version")
        if self.image is not None and not self.media_type.startswith("image/"):
            raise ValueError("Image analysis requires an image media type")
        if self.text is not None and (
            self.media_type != "text/plain" or self.text.characters > self.size_bytes
        ):
            raise ValueError("Text analysis does not match the original")
