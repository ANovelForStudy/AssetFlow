"""Base entity with identity and timestamps."""

from collections.abc import Hashable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import cast, override

from src.shared.domain.error import DomainError, InconsistentTimeError


@dataclass(eq=False, kw_only=True)
class Entity[EntityId: Hashable]:
    """An entity whose equality is determined exclusively by its identity."""

    id: EntityId
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        """Ensure the persisted timeline is internally consistent."""
        if self.updated_at < self.created_at:
            message = "Entity updated_at cannot be earlier than created_at"
            raise InconsistentTimeError(message)

    @override
    def __setattr__(self, name: str, value: object) -> None:
        """Prevent accidental mutation of an established entity identifier."""
        if name == "id" and hasattr(self, "id"):
            raise DomainError("Changing an entity ID is not allowed")
        super().__setattr__(name, value)

    def touch(self, updated_at: datetime | None = None) -> None:
        """Record that the entity has changed."""
        new_updated_at = updated_at or datetime.now(UTC)
        if new_updated_at < self.created_at:
            message = "Entity updated_at cannot be earlier than created_at"
            raise InconsistentTimeError(message)
        self.updated_at = new_updated_at

    @override
    def __eq__(self, other: object) -> bool:
        """Compare entities by identity when they have the same concrete type."""
        if not isinstance(other, Entity) or type(self) is not type(other):
            return NotImplemented
        other_id = cast("Hashable", other.id)
        return self.id == other_id

    @override
    def __hash__(self) -> int:
        """Make entities usable in sets and mappings by identity."""
        return hash(self.id)
