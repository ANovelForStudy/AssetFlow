"""Application lifetime dependencies and request composition."""

from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from src.contexts.user.domain.value_objects.password_hash import PasswordHash
from src.contexts.user.infrastructure.adapters.security.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from src.infrastructure.security.browser import BrowserSessions
from src.infrastructure.security.jwt import JWTSigner
from src.setup.settings import Settings


@dataclass(slots=True)
class Runtime:
    """Owned resources disposed by the application lifespan."""

    settings: Settings
    engine: AsyncEngine
    sessions: async_sessionmaker[AsyncSession]
    valkey: Redis
    browser: BrowserSessions
    signer: JWTSigner
    hasher: Argon2PasswordHasher
    dummy_hash: PasswordHash
