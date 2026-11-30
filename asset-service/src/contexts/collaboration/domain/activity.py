"""Immutable workspace activity entries and their supported actions."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from src.contexts.collaboration.domain.roles import Role


class Action(StrEnum):
    ASSET_UPLOADED = "asset.uploaded"
    ASSET_TRASHED = "asset.trashed"
    ASSET_RESTORED = "asset.restored"
    ASSET_PURGED = "asset.purged"
    INVITATION_CREATED = "invitation.created"
    INVITATION_ACCEPTED = "invitation.accepted"
    MEMBER_ROLE_CHANGED = "member.role_changed"
    MEMBER_REMOVED = "member.removed"


@dataclass(frozen=True, slots=True)
class Activity:
    """Snapshot of a committed action, independent of the resource lifetime."""

    id: UUID
    workspace_id: UUID
    occurred_at: datetime
    actor_id: UUID
    actor_name: str
    action: Action
    resource_id: UUID
    resource_label: str | None = None
    previous_role: Role | None = None
    new_role: Role | None = None
