"""Authenticate passwords without blocking the event loop."""

import asyncio

from src.contexts.identity.application.contracts import IdentityRepository, Principal
from src.contexts.identity.application.errors import AuthenticationError
from src.contexts.identity.domain.value_objects import AccountStatus
from src.contexts.user.domain.ports.password_hasher import PasswordHasher
from src.contexts.user.domain.value_objects.password_hash import PasswordHash


class Login:
    """Verify credentials and transparently upgrade obsolete password hashes."""

    def __init__(
        self,
        repository: IdentityRepository,
        hasher: PasswordHasher,
        dummy_hash: PasswordHash,
    ) -> None:
        self._repository = repository
        self._hasher = hasher
        self._dummy_hash = dummy_hash

    async def execute(self, *, email: str, password: str) -> Principal:
        """Return the current principal for valid, active credentials."""
        user = await self._repository.find_by_email(email)
        password_hash = user.password_hash if user else self._dummy_hash
        valid = await asyncio.to_thread(self._hasher.verify, password, password_hash)
        if not valid or user is None or user.status is not AccountStatus.ACTIVE:
            message = "Invalid credentials"
            raise AuthenticationError(message)
        if self._hasher.needs_rehash(password_hash):
            user.change_password(await asyncio.to_thread(self._hasher.hash, password))
            await self._repository.update_password(user)
        return await self._repository.principal(user.id)
