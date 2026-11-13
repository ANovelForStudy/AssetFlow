from typing import Protocol

from src.contexts.identity.domain.entities import User
from src.contexts.identity.domain.value_objects import UserId, Username
from src.contexts.user.domain.value_objects.email_address import EmailAddress


class UserRepository(Protocol):
    """Persistence boundary for the identity aggregate."""

    async def get(self, user_id: UserId) -> User | None: ...

    async def get_by_email(self, email: EmailAddress) -> User | None: ...

    async def get_by_username(self, username: Username) -> User | None: ...

    async def save(self, user: User) -> None: ...
