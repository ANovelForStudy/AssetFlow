"""Opaque browser sessions and rate limits backed by Valkey."""

import secrets
from uuid import UUID

from redis.asyncio import Redis

from src.contexts.identity.application.errors import AuthenticationError
from src.contexts.oauth.domain.pkce import fingerprint

MAX_ATTEMPTS = 10


class BrowserSessions:
    """Keep short login sessions outside browser-readable storage."""

    def __init__(self, client: Redis) -> None:
        self._client = client

    async def create(self, user_id: UUID) -> str:
        token = secrets.token_urlsafe(48)
        await self._client.set(f"login:{fingerprint(token)}", str(user_id), ex=600)
        return token

    async def subject(self, token: str) -> UUID:
        value = await self._client.get(f"login:{fingerprint(token)}")
        if value is None:
            message = "Login required"
            raise AuthenticationError(message)
        return UUID(value.decode() if isinstance(value, bytes) else value)

    async def remove(self, token: str) -> None:
        await self._client.delete(f"login:{fingerprint(token)}")

    async def allow_attempt(self, key: str) -> bool:
        """Apply an atomic fixed-window limit without recording raw identifiers."""
        script = (
            "local n = redis.call('INCR', KEYS[1]); "
            "if n == 1 then redis.call('EXPIRE', KEYS[1], 60) end; return n"
        )
        result = await self._client.eval(script, 1, f"limit:{fingerprint(key)}")
        return int(result) <= MAX_ATTEMPTS
