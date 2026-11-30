"""Persistence contracts for collaboration with transaction-scoped locking."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from src.contexts.collaboration.application.activity import ActivityQuery
from src.contexts.collaboration.domain.activity import Activity
from src.contexts.collaboration.domain.roles import Role


@dataclass(frozen=True)
class Workspace:
    id: UUID
    name: str
    role: Role


@dataclass(frozen=True)
class Collection:
    id: UUID
    workspace_id: UUID
    name: str


@dataclass(frozen=True)
class Member:
    user_id: UUID
    role: Role
    display_name: str


@dataclass(frozen=True)
class Invitation:
    id: UUID
    workspace_id: UUID
    role: Role
    expires_at: datetime
    consumed: bool


class CollaborationRepository(Protocol):
    async def lock(self, workspace_id: UUID) -> None: ...
    async def role(self, workspace_id: UUID, user_id: UUID) -> Role | None: ...
    async def workspaces(self, user_id: UUID) -> list[Workspace]: ...
    async def create(self, name: str, owner_id: UUID, display_name: str) -> Workspace: ...
    async def members(self, workspace_id: UUID) -> list[Member]: ...
    async def assign(
        self, workspace_id: UUID, user_id: UUID, role: Role | None, display_name: str = ""
    ) -> None: ...
    async def collections(self, workspace_id: UUID) -> list[Collection]: ...
    async def collection(self, collection_id: UUID) -> Collection | None: ...
    async def create_collection(self, workspace_id: UUID, name: str) -> Collection: ...
    async def asset_collection(self, asset_id: UUID) -> UUID | None: ...
    async def bind(self, asset_id: UUID, collection_id: UUID) -> None: ...
    async def identifiers(self, collection_id: UUID) -> list[UUID]: ...
    async def invite(self, invitation: Invitation, digest: str) -> None: ...
    async def invitation(self, digest: str) -> Invitation | None: ...
    async def invitations(self, workspace_id: UUID) -> list[Invitation]: ...
    async def consume(self, invitation_id: UUID, workspace_id: UUID) -> None: ...
    async def append_activity(self, entry: Activity) -> None: ...
    async def activity(
        self, workspace_id: UUID, query: ActivityQuery
    ) -> list[Activity]: ...
    async def commit(self) -> None: ...
