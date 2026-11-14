"""Register a local password identity."""

import asyncio
from uuid import uuid4

from src.contexts.identity.application.contracts import IdentityRepository, Principal
from src.contexts.identity.domain.entities import User
from src.contexts.identity.domain.value_objects import AccountStatus, UserId, Username
from src.contexts.user.domain.ports.password_hasher import PasswordHasher
from src.contexts.user.domain.value_objects.email_address import EmailAddress


class Register:
    """Create a member with an Argon2 password hash."""

    def __init__(self, repository: IdentityRepository, hasher: PasswordHasher) -> None:
        self._repository = repository
        self._hasher = hasher

    async def execute(self, *, email: str, username: str, password: str) -> Principal:
        """Validate domain values and persist a new identity."""
        user = User(
            id=UserId(uuid4()),
            email=EmailAddress(email),
            username=Username(username),
            password_hash=await asyncio.to_thread(self._hasher.hash, password),
            status=AccountStatus.ACTIVE,
        )
        await self._repository.add(user)
        return await self._repository.principal(user.id)
