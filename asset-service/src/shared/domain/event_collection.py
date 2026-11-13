"""Buffered domain events owned by an aggregate."""

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass, field

from src.shared.domain.event import Event


@dataclass
class EventsCollection:
    """Collect events until the application layer persists and publishes them."""

    _events: deque[Event] = field(default_factory=deque, repr=False)

    def add(self, event: Event) -> None:
        """Record a new event raised by the aggregate."""
        self._events.append(event)

    def pull(self) -> Iterator[Event]:
        """Yield all pending events once and clear the collection."""
        pending_events = tuple(self._events)
        self._events.clear()
        return iter(pending_events)
