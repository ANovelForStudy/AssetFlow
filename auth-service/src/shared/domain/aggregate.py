from collections.abc import Hashable
from dataclasses import dataclass, field

from src.shared.domain.entity import Entity
from src.shared.domain.event_collection import EventsCollection


@dataclass(
    eq=False,
    kw_only=True,
)
class Aggregate[EntityId: Hashable](Entity[EntityId]):
    events_collection: EventsCollection = field(default_factory=EventsCollection)
