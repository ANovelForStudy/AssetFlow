"""Bounded upload workflow with service-generated object keys."""

from uuid import uuid4

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.interactors import (
    RegisterAssetCommand,
    RegisterAssetInteractor,
)
from src.contexts.asset.application.storage import BinaryStorage
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import OriginalFilename

MAX_UPLOAD_BYTES = 20 * 1_024 * 1_024
CONTENT_TYPES = frozenset({
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "application/pdf",
    "text/plain",
})


class Upload:
    """Store an original and commit its metadata and processing outbox entry."""

    def __init__(self, storage: BinaryStorage, register: RegisterAssetInteractor) -> None:
        self._storage = storage
        self._register = register

    async def execute(
        self, actor: Actor, filename: str, content_type: str, content: bytes
    ) -> Asset:
        actor.require("assets:upload")
        OriginalFilename(filename)
        if content_type not in CONTENT_TYPES or not 0 < len(content) <= MAX_UPLOAD_BYTES:
            raise ValueError("Unsupported type or invalid file size")
        key = f"originals/{actor.id}/{uuid4()}"
        await self._storage.put(key, content, content_type)
        return await self._register.execute(
            RegisterAssetCommand(
                owner_id=actor.id,
                original_filename=filename,
                content_type=content_type,
                size_bytes=len(content),
                object_key=key,
            )
        )
