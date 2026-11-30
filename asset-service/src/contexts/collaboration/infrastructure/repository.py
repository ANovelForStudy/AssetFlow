"""SQL implementation using the same transaction as assets and their outbox."""

from uuid import UUID, uuid4

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.asset.infrastructure.persistence import AssetModel
from src.contexts.collaboration.application.activity import ActivityQuery
from src.contexts.collaboration.application.contracts import (
    Collection,
    Invitation,
    Member,
    Workspace,
)
from src.contexts.collaboration.domain.activity import Activity
from src.contexts.collaboration.domain.roles import Role
from src.contexts.collaboration.infrastructure.activity.repository import SQLActivity
from src.contexts.collaboration.infrastructure.models import (
    BindingRecord,
    CollectionRecord,
    InvitationRecord,
    MemberRecord,
    WorkspaceRecord,
)


class SQLCollaboration:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._activity = SQLActivity(session)

    async def lock(self, workspace_id: UUID) -> None:
        await self._session.scalar(
            select(WorkspaceRecord.id)
            .where(WorkspaceRecord.id == workspace_id)
            .with_for_update()
        )

    async def role(self, workspace_id: UUID, user_id: UUID) -> Role | None:
        value = await self._session.scalar(
            select(MemberRecord.role).where(
                MemberRecord.workspace_id == workspace_id, MemberRecord.user_id == user_id
            )
        )
        return Role(value) if value is not None else None

    async def workspaces(self, user_id: UUID) -> list[Workspace]:
        rows = await self._session.execute(
            select(WorkspaceRecord, MemberRecord.role)
            .join(MemberRecord)
            .where(MemberRecord.user_id == user_id)
            .order_by(WorkspaceRecord.name, WorkspaceRecord.id)
        )
        return [
            Workspace(workspace.id, workspace.name, Role(role))
            for workspace, role in rows.tuples()
        ]

    async def create(self, name: str, owner_id: UUID, display_name: str) -> Workspace:
        identifier = uuid4()
        self._session.add(WorkspaceRecord(id=identifier, name=name))
        await self._session.flush()
        await self.assign(identifier, owner_id, Role.OWNER, display_name)
        return Workspace(identifier, name, Role.OWNER)

    async def members(self, workspace_id: UUID) -> list[Member]:
        rows = await self._session.scalars(
            select(MemberRecord)
            .where(MemberRecord.workspace_id == workspace_id)
            .order_by(MemberRecord.user_id)
        )
        return [Member(row.user_id, Role(row.role), row.display_name) for row in rows]

    async def assign(
        self, workspace_id: UUID, user_id: UUID, role: Role | None, display_name: str = ""
    ) -> None:
        if role is None:
            await self._session.execute(
                delete(MemberRecord).where(
                    MemberRecord.workspace_id == workspace_id,
                    MemberRecord.user_id == user_id,
                )
            )
        else:
            await self._session.execute(
                insert(MemberRecord)
                .values(
                    workspace_id=workspace_id,
                    user_id=user_id,
                    role=role.value,
                    display_name=display_name,
                )
                .on_conflict_do_update(
                    index_elements=["workspace_id", "user_id"], set_={"role": role.value}
                )
            )

    async def collections(self, workspace_id: UUID) -> list[Collection]:
        rows = await self._session.scalars(
            select(CollectionRecord)
            .where(CollectionRecord.workspace_id == workspace_id)
            .order_by(CollectionRecord.name, CollectionRecord.id)
        )
        return [Collection(row.id, row.workspace_id, row.name) for row in rows]

    async def collection(self, collection_id: UUID) -> Collection | None:
        row = await self._session.get(CollectionRecord, collection_id)
        return Collection(row.id, row.workspace_id, row.name) if row is not None else None

    async def create_collection(self, workspace_id: UUID, name: str) -> Collection:
        identifier = uuid4()
        self._session.add(
            CollectionRecord(id=identifier, workspace_id=workspace_id, name=name)
        )
        await self._session.flush()
        return Collection(identifier, workspace_id, name)

    async def asset_collection(self, asset_id: UUID) -> UUID | None:
        return await self._session.scalar(
            select(BindingRecord.collection_id).where(BindingRecord.asset_id == asset_id)
        )

    async def bind(self, asset_id: UUID, collection_id: UUID) -> None:
        self._session.add(BindingRecord(asset_id=asset_id, collection_id=collection_id))
        await self._session.flush()

    async def identifiers(self, collection_id: UUID) -> list[UUID]:
        rows = await self._session.scalars(
            select(BindingRecord.asset_id)
            .join(AssetModel, AssetModel.id == BindingRecord.asset_id)
            .where(
                BindingRecord.collection_id == collection_id,
                AssetModel.deleted_at.is_(None),
            )
            .order_by(BindingRecord.asset_id)
            .limit(10_001)
        )
        return list(rows)

    async def invite(self, invitation: Invitation, digest: str) -> None:
        self._session.add(
            InvitationRecord(
                id=invitation.id,
                workspace_id=invitation.workspace_id,
                role=invitation.role.value,
                digest=digest,
                expires_at=invitation.expires_at,
                consumed=False,
            )
        )

    @staticmethod
    def _invitation(row: InvitationRecord) -> Invitation:
        return Invitation(
            row.id, row.workspace_id, Role(row.role), row.expires_at, row.consumed
        )

    async def invitation(self, digest: str) -> Invitation | None:
        row = await self._session.scalar(
            select(InvitationRecord)
            .where(InvitationRecord.digest == digest)
            .execution_options(populate_existing=True)
        )
        return self._invitation(row) if row is not None else None

    async def invitations(self, workspace_id: UUID) -> list[Invitation]:
        rows = await self._session.scalars(
            select(InvitationRecord)
            .where(InvitationRecord.workspace_id == workspace_id)
            .order_by(InvitationRecord.expires_at.desc())
        )
        return [self._invitation(row) for row in rows]

    async def consume(self, invitation_id: UUID, workspace_id: UUID) -> None:
        await self._session.execute(
            update(InvitationRecord)
            .where(
                InvitationRecord.id == invitation_id,
                InvitationRecord.workspace_id == workspace_id,
            )
            .values(consumed=True)
        )

    async def append_activity(self, entry: Activity) -> None:
        self._activity.append(entry)

    async def activity(self, workspace_id: UUID, query: ActivityQuery) -> list[Activity]:
        return await self._activity.page(workspace_id, query)

    async def commit(self) -> None:
        await self._session.commit()
