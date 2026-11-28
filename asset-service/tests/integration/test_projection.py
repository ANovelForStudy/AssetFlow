"""SQL intent survives a document-store failure and disappears after retry."""

import os
from unittest.mock import AsyncMock
from uuid import uuid4

import allure
import msgspec
import pytest
from pymongo.errors import ConnectionFailure
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from testcontainers.community.postgres import PostgresContainer

from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.infrastructure.metadata.client import MongoMetadata
from src.contexts.asset.infrastructure.metadata.relay import project_batch
from src.contexts.asset.infrastructure.models import Base, MetadataRecord

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Asset Metadata"),
    pytest.mark.skipif(
        os.getenv("RUN_CONTAINER_TESTS") != "1", reason="Enable Docker integration tests"
    ),
]


async def test_failed_document_write_preserves_committed_intent_for_retry() -> None:
    identifier = uuid4()
    body = msgspec.json.encode(
        Analysis(sha256="a" * 64, size_bytes=12, media_type="text/plain")
    )
    collection = AsyncMock()
    collection.replace_one.side_effect = ConnectionFailure("Injected outage")
    store = MongoMetadata(collection)
    with PostgresContainer("postgres:17-alpine", driver="asyncpg") as container:
        engine = create_async_engine(container.get_connection_url())
        try:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            sessions = async_sessionmaker(engine, expire_on_commit=False)
            async with sessions() as session, session.begin():
                session.add(MetadataRecord(asset_id=identifier, body=body))

            with pytest.raises(ConnectionFailure):
                await project_batch(sessions, store)

            async with sessions() as session:
                intent = await session.get(MetadataRecord, identifier)
                assert intent is not None
                assert intent.body == body

            collection.replace_one.side_effect = None

            await project_batch(sessions, store)

            async with sessions() as session:
                assert await session.get(MetadataRecord, identifier) is None
            assert collection.replace_one.await_count == 2
        finally:
            await engine.dispose()
