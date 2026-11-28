"""Real PostgreSQL isolation and single-use invitation concurrency checks."""

import asyncio
import os
from collections.abc import Iterator
from uuid import uuid4

import allure
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from testcontainers.community.postgres import PostgresContainer

from src.contexts.asset.application.access import Actor
from src.contexts.asset.application.interactors import (
    RegisterAssetCommand,
    RegisterAssetInteractor,
)
from src.contexts.asset.domain.value_objects import OwnerId
from src.contexts.asset.infrastructure.models import Base, OutboxRecord
from src.contexts.asset.infrastructure.outbox.publisher import OutboxPublisher
from src.contexts.asset.infrastructure.persistence import SQLAlchemyAssetRepository
from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.domain.roles import Role
from src.contexts.collaboration.infrastructure.repository import SQLCollaboration

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Workspace Collaboration"),
    pytest.mark.skipif(
        os.getenv("RUN_CONTAINER_TESTS") != "1", reason="Enable Docker integration tests"
    ),
]


@pytest.fixture(scope="module")
def database_url() -> Iterator[str]:
    with PostgresContainer("postgres:17-alpine", driver="asyncpg") as container:
        yield container.get_connection_url()


async def test_collection_assets_survive_uploader_removal_without_private_access(
    database_url: str,
) -> None:
    engine = create_async_engine(database_url)
    owner = Actor(uuid4(), frozenset({"assets:upload"}), "Owner")
    editor = Actor(uuid4(), frozenset({"assets:read", "assets:manage"}), "Editor")
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with sessions() as session:
            team = Collaboration(SQLCollaboration(session))
            workspace = await team.create(owner, "Design")
            collection = await team.create_collection(owner, workspace.id, "Brand")
            token = await team.invite(owner, workspace.id, Role.EDITOR)
            await team.accept(editor, token)
            assets = SQLAlchemyAssetRepository(session)
            registration = RegisterAssetInteractor(assets, OutboxPublisher(session), team)

            asset = await registration.execute(
                RegisterAssetCommand(
                    owner_id=editor.id,
                    original_filename="brand.txt",
                    content_type="text/plain",
                    size_bytes=5,
                    object_key=f"originals/{uuid4()}",
                    collection_id=collection.id,
                    actor=editor,
                )
            )

            assert await session.scalar(select(OutboxRecord)) is not None
            assert not await assets.list_by_owner(OwnerId(editor.id), limit=10, offset=0)
            assert [
                value.id
                for value in await assets.list_collection(collection.id, None, 10, 0)
            ] == [asset.id]
            await team.assign(owner, workspace.id, editor.id, None)
            with pytest.raises(PermissionError):
                await team.require_asset(editor, asset, "assets:read")
            await team.require_asset(owner, asset, "assets:read")
    finally:
        await engine.dispose()


async def test_only_one_concurrent_acceptance_can_consume_an_invitation(
    database_url: str,
) -> None:
    engine = create_async_engine(database_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    owner = Actor(uuid4(), frozenset({"assets:upload"}))
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with sessions() as session:
            team = Collaboration(SQLCollaboration(session))
            workspace = await team.create(owner, "Concurrent")
            token = await team.invite(owner, workspace.id, Role.VIEWER)

        async def accept() -> bool:
            async with sessions() as session:
                try:
                    await Collaboration(SQLCollaboration(session)).accept(
                        Actor(uuid4(), frozenset()), token
                    )
                except ValueError:
                    return False
                return True

        results = await asyncio.gather(accept(), accept())

        assert sorted(results) == [False, True]
        async with sessions() as session:
            assert len(await SQLCollaboration(session).members(workspace.id)) == 2
    finally:
        await engine.dispose()


async def test_search_results_cannot_cross_collection_boundaries(
    database_url: str,
) -> None:
    engine = create_async_engine(database_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    actor = Actor(uuid4(), frozenset({"assets:upload"}))
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with sessions() as session:
            team = Collaboration(SQLCollaboration(session))
            first = await team.create(actor, "First")
            second = await team.create(actor, "Second")
            first_collection = await team.create_collection(actor, first.id, "Files")
            second_collection = await team.create_collection(actor, second.id, "Files")
            assets = SQLAlchemyAssetRepository(session)
            registration = RegisterAssetInteractor(assets, OutboxPublisher(session), team)
            asset = await registration.execute(
                RegisterAssetCommand(
                    owner_id=actor.id,
                    original_filename="private.txt",
                    content_type="text/plain",
                    size_bytes=5,
                    object_key=f"originals/{uuid4()}",
                    collection_id=second_collection.id,
                    actor=actor,
                )
            )

            result = await assets.list_collection(first_collection.id, [asset.id], 10, 0)

            assert result == []
    finally:
        await engine.dispose()
