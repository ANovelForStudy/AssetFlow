from typing import override

from argon2 import (
    PasswordHasher as _Argon2LibPasswordHasher,
    Type,
)
from argon2.exceptions import InvalidHashError, VerificationError

from src.contexts.user.domain.ports.password_hasher import PasswordHasher
from src.contexts.user.domain.value_objects.password_hash import PasswordHash


class Argon2PasswordHasher(PasswordHasher):
    def __init__(self) -> None:
        self._password_hasher = _Argon2LibPasswordHasher(
            time_cost=3,
            memory_cost=65_536,
            parallelism=4,
            hash_len=32,
            salt_len=16,
            type=Type.ID,
        )

    @override
    def hash(
        self,
        plain_password: str,
    ) -> PasswordHash:
        encoded_hash = self._password_hasher.hash(
            password=plain_password,
        )
        return PasswordHash(value=encoded_hash)

    @override
    def verify(
        self,
        plain_password: str,
        password_hash: PasswordHash,
    ) -> bool:
        try:
            return self._password_hasher.verify(
                hash=password_hash.value,
                password=plain_password,
            )
        except (
            InvalidHashError,
            VerificationError,
        ):
            return False

    @override
    def needs_rehash(self, password_hash: PasswordHash) -> bool:
        """Returns whether a successful login should replace an old hash."""
        return self._password_hasher.check_needs_rehash(password_hash.value)
