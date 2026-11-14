"""Object-storage boundary used by asset workflows."""

from typing import Protocol


class BinaryStorage(Protocol):
    """Object keys are service-generated and never accepted from clients."""

    async def put(self, key: str, content: bytes, content_type: str) -> None:
        """Persist an original object."""
        ...

    async def read(self, key: str) -> bytes:
        """Read an authorized object."""
        ...

    async def remove(self, key: str) -> None:
        """Remove an object idempotently."""
        ...
