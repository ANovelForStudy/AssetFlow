"""Workspace use cases and authoritative resource access decisions."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from src.contexts.asset.application.access import Actor
from src.contexts.asset.domain.entities import Asset
from src.contexts.collaboration.application.contracts import (
    CollaborationRepository,
    Collection,
    Invitation,
    Member,
    Workspace,
)
from src.contexts.collaboration.domain.roles import Role, require_assignment

MAX_NAME_LENGTH = 100


def valid_name(name: str) -> str:
    value = name.strip()
    if not value or len(value) > MAX_NAME_LENGTH:
        raise ValueError("Name must contain 1 to 100 characters")
    return value


class Collaboration:
    def __init__(self, repository: CollaborationRepository) -> None:
        self._repository = repository

    async def require_role(self, actor: Actor, workspace_id: UUID) -> Role:
        """Serialize membership mutations and decisions on the workspace row."""
        await self._repository.lock(workspace_id)
        role = await self._repository.role(workspace_id, actor.id)
        if role is None:
            raise PermissionError("Workspace unavailable")
        return role

    async def workspaces(self, actor: Actor) -> list[Workspace]:
        return await self._repository.workspaces(actor.id)

    async def create(self, actor: Actor, name: str) -> Workspace:
        actor.require("assets:upload")
        workspace = await self._repository.create(
            valid_name(name), actor.id, actor.display_name
        )
        await self._repository.commit()
        return workspace

    async def collections(self, actor: Actor, workspace_id: UUID) -> list[Collection]:
        await self.require_role(actor, workspace_id)
        return await self._repository.collections(workspace_id)

    async def create_collection(
        self, actor: Actor, workspace_id: UUID, name: str
    ) -> Collection:
        role = await self.require_role(actor, workspace_id)
        role.require("collections:create")
        collection = await self._repository.create_collection(
            workspace_id, valid_name(name)
        )
        await self._repository.commit()
        return collection

    async def members(self, actor: Actor, workspace_id: UUID) -> list[Member]:
        await self.require_role(actor, workspace_id)
        return await self._repository.members(workspace_id)

    async def assign(
        self, actor: Actor, workspace_id: UUID, user_id: UUID, desired: Role | None
    ) -> None:
        role = await self.require_role(actor, workspace_id)
        target = await self._repository.role(workspace_id, user_id)
        if target is None:
            raise ValueError("Use an invitation to add a member")
        require_assignment(role, target, desired)
        await self._repository.assign(workspace_id, user_id, desired)
        await self._repository.commit()

    async def invite(self, actor: Actor, workspace_id: UUID, desired: Role) -> str:
        role = await self.require_role(actor, workspace_id)
        require_assignment(role, None, desired)
        token = secrets.token_urlsafe(32)
        invitation = Invitation(
            uuid4(),
            workspace_id,
            desired,
            datetime.now(UTC) + timedelta(days=2),
            consumed=False,
        )
        await self._repository.invite(invitation, self._digest(token))
        await self._repository.commit()
        return token

    async def invitations(self, actor: Actor, workspace_id: UUID) -> list[Invitation]:
        role = await self.require_role(actor, workspace_id)
        role.require("members:manage")
        return await self._repository.invitations(workspace_id)

    async def revoke(self, actor: Actor, workspace_id: UUID, invitation_id: UUID) -> None:
        role = await self.require_role(actor, workspace_id)
        role.require("members:manage")
        await self._repository.consume(invitation_id, workspace_id)
        await self._repository.commit()

    async def accept(self, actor: Actor, token: str) -> UUID:
        digest = self._digest(token)
        invitation = await self._repository.invitation(digest)
        if invitation is None:
            raise ValueError("Invitation unavailable")
        await self._repository.lock(invitation.workspace_id)
        invitation = await self._repository.invitation(digest)
        if (
            invitation is None
            or invitation.consumed
            or invitation.expires_at <= datetime.now(UTC)
        ):
            raise ValueError("Invitation unavailable")
        if await self._repository.role(invitation.workspace_id, actor.id) is not None:
            raise ValueError("Already a member")
        await self._repository.assign(
            invitation.workspace_id, actor.id, invitation.role, actor.display_name
        )
        await self._repository.consume(invitation.id, invitation.workspace_id)
        await self._repository.commit()
        return invitation.workspace_id

    async def require_asset(self, actor: Actor, asset: Asset, permission: str) -> None:
        collection_id = await self._repository.asset_collection(asset.id)
        if collection_id is None:
            actor.require_asset(asset, permission)
            return
        role = await self.collection_role(actor, collection_id)
        role.require(permission)

    async def collection_role(self, actor: Actor, collection_id: UUID) -> Role:
        collection = await self._repository.collection(collection_id)
        if collection is None:
            raise PermissionError("Collection unavailable")
        return await self.require_role(actor, collection.workspace_id)

    async def require_collection(self, actor: Actor, collection_id: UUID) -> None:
        role = await self.collection_role(actor, collection_id)
        role.require("assets:upload")

    async def require_recovery(self, actor: Actor, collection_id: UUID) -> None:
        role = await self.collection_role(actor, collection_id)
        role.require("assets:restore")

    async def bind(self, actor: Actor, asset_id: UUID, collection_id: UUID) -> None:
        await self.require_collection(actor, collection_id)
        await self._repository.bind(asset_id, collection_id)

    @staticmethod
    def _digest(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()
