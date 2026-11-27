"""Own HTTP clients and the cancellable outbox relay."""

import asyncio
import contextlib
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from litestar import Litestar
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.contexts.asset.infrastructure.metadata.client import MongoMetadata
from src.contexts.asset.infrastructure.metadata.relay import project_metadata
from src.contexts.asset.infrastructure.outbox.relay import relay
from src.contexts.asset.infrastructure.search.client import ElasticsearchSearch
from src.contexts.asset.infrastructure.search.relay import project
from src.contexts.asset.infrastructure.versions.retention import retain
from src.infrastructure.telemetry import start_telemetry
from src.setup.config import Settings
from src.setup.logging import configure_logging


@asynccontextmanager
async def lifespan(app: Litestar) -> AsyncGenerator[None]:
    """Start dependency clients and stop background work before closing the container."""
    configure_logging()
    telemetry = start_telemetry("asset-service")
    settings = await app.state.dishka_container.get(Settings)
    sessions = await app.state.dishka_container.get(async_sessionmaker[AsyncSession])
    async with httpx.AsyncClient(base_url=settings.auth_url, timeout=5) as client:
        app.state.auth_client = client
        task = asyncio.create_task(relay(sessions, settings.broker_url))
        search = await app.state.dishka_container.get(ElasticsearchSearch)
        projection = asyncio.create_task(project(sessions, search))
        store = await app.state.dishka_container.get(MongoMetadata)
        retention = asyncio.create_task(retain(sessions))
        metadata = asyncio.create_task(project_metadata(sessions, store))
        try:
            yield
        finally:
            retention.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await retention
            task.cancel()
            projection.cancel()
            metadata.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
            with contextlib.suppress(asyncio.CancelledError):
                await projection
            with contextlib.suppress(asyncio.CancelledError):
                await metadata
            if telemetry is not None:
                await asyncio.to_thread(telemetry.close)
