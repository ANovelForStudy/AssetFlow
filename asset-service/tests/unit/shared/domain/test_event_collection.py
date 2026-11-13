from dataclasses import dataclass

from src.shared.domain.event import Event
from src.shared.domain.event_collection import EventsCollection


@dataclass(frozen=True, kw_only=True)
class AssetUploaded(Event):
    asset_id: str


def test_pull_returns_pending_events_and_clears_collection() -> None:
    collection = EventsCollection()
    event = AssetUploaded(asset_id="asset-1")
    collection.add(event)

    assert tuple(collection.pull()) == (event,)
    assert tuple(collection.pull()) == ()
