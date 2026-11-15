"""Acquire and dispose process-owned infrastructure resources."""

import asyncio
import secrets
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from loguru import logger
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.contexts.user.infrastructure.adapters.security.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from src.infrastructure.security.browser import BrowserSessions
from src.infrastructure.security.jwt import JWTSigner
from src.infrastructure.telemetry import start_telemetry
from src.setup.logging import configure_logging
from src.setup.runtime import Runtime
from src.setup.settings import Settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    configure_logging()
    telemetry = start_telemetry("auth-service")
    settings = Settings()  # type: ignore[call-arg]  # Environment-backed settings.
    engine = create_async_engine(
        settings.database_url.get_secret_value(), pool_pre_ping=True
    )
    valkey = Redis.from_url(settings.valkey_url.get_secret_value(), decode_responses=True)
    hasher = Argon2PasswordHasher()
    app.state.runtime = Runtime(
        settings,
        engine,
        async_sessionmaker(engine, expire_on_commit=False),
        valkey,
        BrowserSessions(valkey),
        JWTSigner(settings),
        hasher,
        await asyncio.to_thread(hasher.hash, secrets.token_urlsafe(32)),
    )
    try:
        await valkey.ping()
        logger.info("Authentication service started")
        yield
    finally:
        await valkey.aclose()
        await engine.dispose()
        logger.info("Authentication service stopped")
        if telemetry is not None:
            await asyncio.to_thread(telemetry.close)
