"""Verify the journal with PostgreSQL transactions and workspace boundaries."""

import os
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import allure
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.deletion import DeleteAsset
from src.contexts.asset.application.interactors import (
    RegisterAssetCommand,
    RegisterAssetInteractor,
)
from src.contexts.asset.application.trash import Trash
from src.contexts.asset.infrastructure.models import AssetModel, Base
from src.contexts.asset.infrastructure.outbox.publisher import OutboxPublisher
from src.contexts.asset.infrastructure.persistence import SQLAlchemyAssetRepository
from src.contexts.collaboration.application.activity import ActivityQuery
from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.domain.activity import Action
from src.contexts.collaboration.domain.roles import Role
from src.contexts.collaboration.infrastructure.repository import SQLCollaboration

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Workspace Activity"),
    pytest.mark.skipif(
        os.getenv("RUN_CONTAINER_TESTS") != "1", reason="Enable Docker integration tests"
    ),
]


@pytest.fixture
async def sessions(database_url: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Expose isolated request sessions against the disposable PostgreSQL service."""
    engine = create_async_engine(database_url)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        yield async_sessionmaker(engine, expire_on_commit=False)
    finally:
        await engine.dispose()


def upload(actor: Actor, collection: UUID | None) -> RegisterAssetCommand:
    """Build a unique object registration without reaching the binary store."""
    identifier = uuid4()
    return RegisterAssetCommand(
        actor.id,
        f"{identifier}.txt",
        "text/plain",
        5,
        f"originals/{identifier}",
        collection_id=collection,
        actor=actor,
    )


async def test_owners_can_filter_and_page_their_workspaces_activity(
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    owner = Actor(uuid4(), frozenset({"assets:upload"}), "Owner")
    editor = Actor(uuid4(), frozenset({"assets:upload"}), "Designer")
    async with sessions() as session:
        service = Collaboration(SQLCollaboration(session))
        workspace = await service.create(owner, "Design")
        collection = await service.create_collection(owner, workspace.id, "Brand")
        token = await service.invite(owner, workspace.id, Role.VIEWER)
        await service.accept(editor, token)
        await service.assign(owner, workspace.id, editor.id, Role.EDITOR)
        repository = SQLAlchemyAssetRepository(session)
        publisher = OutboxPublisher(session)
        registration = RegisterAssetInteractor(repository, publisher, service)
        command = upload(editor, collection.id)
        asset = await registration.execute(command)
        await registration.execute(upload(owner, None))
        await DeleteAsset(repository, service).execute(editor, asset.id)
        await Trash(repository, service, publisher).restore(owner, asset.id)

        first = await service.activity(owner, workspace.id, ActivityQuery(limit=2))
        second = await service.activity(
            owner, workspace.id, ActivityQuery(before=first.next_cursor)
        )
        selected = await service.activity(
            owner,
            workspace.id,
            ActivityQuery(actor_id=editor.id, action=Action.ASSET_UPLOADED),
        )

        assert [entry.action for entry in first.entries + second.entries] == [
            Action.ASSET_RESTORED,
            Action.ASSET_TRASHED,
            Action.ASSET_UPLOADED,
            Action.MEMBER_ROLE_CHANGED,
            Action.INVITATION_ACCEPTED,
            Action.INVITATION_CREATED,
        ]
        assert second.next_cursor is None
        (entry,) = selected.entries
        assert (entry.actor_name, entry.resource_id, entry.resource_label) == (
            "Designer",
            asset.id,
            command.original_filename,
        )


async def test_members_cannot_read_or_reuse_cursors_from_another_workspace(
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    owner = Actor(uuid4(), frozenset({"assets:upload"}), "Owner")
    stranger = Actor(uuid4(), frozenset({"assets:upload"}), "Stranger")
    async with sessions() as session:
        service = Collaboration(SQLCollaboration(session))
        workspace = await service.create(owner, "Design")
        other = await service.create(stranger, "Other")
        await service.invite(owner, workspace.id, Role.VIEWER)
        await service.invite(owner, workspace.id, Role.EDITOR)
        first = await service.activity(owner, workspace.id, ActivityQuery(limit=1))

        other_page = await service.activity(stranger, other.id, ActivityQuery())

        assert other_page.entries == []
        assert first.next_cursor is not None
        with pytest.raises(PermissionError):
            await service.activity(stranger, workspace.id, ActivityQuery())
        with pytest.raises(ValueError, match="Invalid activity cursor"):
            await service.activity(
                stranger, other.id, ActivityQuery(before=first.next_cursor)
            )


async def test_a_rolled_back_upload_never_appears_in_activity(
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    owner = Actor(uuid4(), frozenset({"assets:upload"}), "Owner")
    async with sessions() as session:
        service = Collaboration(SQLCollaboration(session))
        workspace = await service.create(owner, "Design")
        collection = await service.create_collection(owner, workspace.id, "Brand")
        command = upload(owner, collection.id)

        async def fail_publication(**_event: object) -> None:
            await session.flush()
            raise RuntimeError("Injected outbox failure")

        repository = SQLAlchemyAssetRepository(session)
        publisher = AsyncMock()
        publisher.publish.side_effect = fail_publication
        registration = RegisterAssetInteractor(repository, publisher, service)

        with pytest.raises(RuntimeError, match="Injected outbox failure"):
            await registration.execute(command)

    async with sessions() as session:
        service = Collaboration(SQLCollaboration(session))
        page = await service.activity(owner, workspace.id, ActivityQuery())
        persisted = await session.scalar(
            select(AssetModel.id).where(AssetModel.object_key == command.object_key)
        )
        assert page.entries == []
        assert persisted is None
