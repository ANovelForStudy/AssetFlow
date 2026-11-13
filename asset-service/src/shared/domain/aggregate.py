"""Aggregate root primitive."""

from collections.abc import Hashable
from dataclasses import dataclass, field

from src.shared.domain.entity import Entity
from src.shared.domain.event_collection import EventsCollection


@dataclass(eq=False, kw_only=True)
class Aggregate[EntityId: Hashable](Entity[EntityId]):
    """Entity boundary that buffers events raised by domain behaviour."""

    events: EventsCollection = field(default_factory=EventsCollection, repr=False)
