"""Base type for immutable domain events."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from src.shared.domain.event_id import EventId


@dataclass(frozen=True, kw_only=True)
class Event:
    """Fact emitted by an aggregate after a successful state transition."""

    event_id: EventId = field(default_factory=lambda: EventId(uuid4()))
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def event_type(self) -> str:
        """Stable, human-readable event type for logging and routing."""
        return type(self).__name__
