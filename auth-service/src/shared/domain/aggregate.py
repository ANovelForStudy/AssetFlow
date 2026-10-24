from collections.abc import Hashable
from dataclasses import dataclass

from src.shared.domain.entity import Entity


@dataclass(
    eq=False,
    kw_only=True,
)
class Aggregate[EntityId: Hashable](Entity[EntityId]):
    events_collection: EventsCollection
