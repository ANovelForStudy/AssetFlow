"""Input and output contracts for the workspace activity feed."""

from dataclasses import dataclass
from uuid import UUID

from src.contexts.collaboration.domain.activity import Action, Activity
from src.contexts.collaboration.domain.roles import Role

MAX_ACTIVITY_PAGE_SIZE = 100


@dataclass(frozen=True, slots=True)
class ActivityQuery:
    actor_id: UUID | None = None
    action: Action | None = None
    before: UUID | None = None
    limit: int = 30


@dataclass(frozen=True, slots=True)
class ActivityPage:
    entries: list[Activity]
    next_cursor: UUID | None


@dataclass(frozen=True, slots=True)
class ActivitySubject:
    id: UUID
    label: str | None = None
    previous_role: Role | None = None
    new_role: Role | None = None
