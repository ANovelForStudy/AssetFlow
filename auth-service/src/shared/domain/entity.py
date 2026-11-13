from collections.abc import Hashable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, override

from src.shared.domain.error import DomainError, InconsistentTimeError


@dataclass(
    eq=False,
    kw_only=True,
)
class Entity[EntityId: Hashable]:
    id: EntityId

    created_at: datetime = field(
        default_factory=lambda: datetime.now(UTC),
    )

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(UTC),
    )

    def __post_init__(self) -> None:
        if self.updated_at < self.created_at:
            message = (
                f"{self.updated_at.strftime('%Y-%m-%d %H:%M:%S')}"
                f" cannot be earlier than"
                f" {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}"
            )

            raise InconsistentTimeError(message)

    @override
    def __setattr__(self, name: str, value: Any) -> None:
        if name == "id" and getattr(self, "id", None) is not None:
            message = "Changing entity ID rejected"

            raise DomainError(message)

        super().__setattr__(name, value)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity):
            return NotImplemented

        return bool(other.id == self.id)

    @override
    def __hash__(self) -> int:
        return hash(self.id)
