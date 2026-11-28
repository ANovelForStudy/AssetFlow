"""Exercise document replacement and deletion against a real isolated MongoDB."""

import os
from uuid import uuid4

import allure
import msgspec
import pytest
from pymongo import AsyncMongoClient
from testcontainers.community.mongodb import MongoDbContainer

from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.infrastructure.metadata.client import MongoMetadata

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Asset Metadata"),
    pytest.mark.skipif(
        os.getenv("RUN_CONTAINER_TESTS") != "1", reason="Enable Docker integration tests"
    ),
]


async def test_metadata_projection_is_idempotent_and_removable() -> None:
    identifier = uuid4()
    analysis = Analysis(sha256="a" * 64, size_bytes=12, media_type="text/plain")
    with MongoDbContainer("mongo:8.0") as container:
        async with AsyncMongoClient[dict[str, object]](
            container.get_connection_url()
        ) as client:
            collection = client["assetflow"]["analyses"]
            store = MongoMetadata(collection)

            await store.project(identifier, msgspec.json.encode(analysis))
            await store.project(identifier, msgspec.json.encode(analysis))

            assert await collection.count_documents({}) == 1
            assert await store.get(identifier) == analysis

            await store.project(identifier, None)
            await store.project(identifier, None)

            assert await store.get(identifier) is None
