"""Federated identity boundary without implicit email-based account linking."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class FederatedIdentity:
    """Verified subject from an explicitly trusted provider."""

    provider: str
    subject: str
    email: str


class FederationRepository(Protocol):
    async def resolve(self, identity: FederatedIdentity) -> UUID:
        """Find a provider subject or create an unlinked member identity."""
        ...
