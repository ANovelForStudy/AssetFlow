from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field

from src.shared.domain.event import Event


@dataclass(
    eq=False,
    frozen=True,
)
class EventsCollection:
    events: deque[Event] = field(default_factory=deque)

    def add_event(self, event: Event) -> None:
        self.events.append(event)

    def remove_event(self, event: Event) -> None:
        self.events.remove(event)

    def pull_events(self) -> Iterable[Event]:
        copy_events: deque[Event] = self.events.copy()
        self.events.clear()

        return iter(copy_events)
