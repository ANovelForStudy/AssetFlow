"""Ports and immutable results for identity workflows."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from src.contexts.identity.domain.entities import User


@dataclass(frozen=True, slots=True)
class Principal:
    """Current identity and effective authorization capabilities."""

    id: UUID
    email: str
    username: str
    permissions: frozenset[str]
    roles: tuple[str, ...]


class IdentityRepository(Protocol):
    """Persist identities without exposing ORM models to application code."""

    async def find_by_email(self, email: str) -> User | None:
        """Find a password identity by normalized email."""
        ...

    async def add(self, user: User) -> None:
        """Insert an identity with the default member role atomically."""
        ...

    async def update_password(self, user: User) -> None:
        """Persist a password hash upgrade."""
        ...

    async def principal(self, user_id: UUID) -> Principal:
        """Read active identity and current permissions."""
        ...
