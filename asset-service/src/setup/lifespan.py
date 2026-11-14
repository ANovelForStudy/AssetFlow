"""Own HTTP clients and the cancellable outbox relay."""

import asyncio
import contextlib
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from litestar import Litestar
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.contexts.asset.infrastructure.outbox.relay import relay
from src.setup.config import Settings
from src.setup.logging import configure_logging


@asynccontextmanager
async def lifespan(app: Litestar) -> AsyncGenerator[None]:
    """Start dependency clients and stop background work before closing the container."""
    configure_logging()
    settings = await app.state.dishka_container.get(Settings)
    sessions = await app.state.dishka_container.get(async_sessionmaker[AsyncSession])
    async with httpx.AsyncClient(base_url=settings.auth_url, timeout=5) as client:
        app.state.auth_client = client
        task = asyncio.create_task(relay(sessions, settings.broker_url))
        try:
            yield
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
