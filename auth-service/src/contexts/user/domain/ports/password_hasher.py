from typing import Protocol

from src.contexts.user.domain.value_objects.password_hash import PasswordHash


class PasswordHasher(Protocol):
    """Creates and verifies password hashes without exposing their encoding."""

    def hash(self, plain_password: str) -> PasswordHash: ...

    def verify(self, plain_password: str, password_hash: PasswordHash) -> bool: ...

    def needs_rehash(self, password_hash: PasswordHash) -> bool: ...
