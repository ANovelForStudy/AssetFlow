import allure

from src.contexts.user.infrastructure.adapters.security.argon2_password_hasher import (
    Argon2PasswordHasher,
)

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("Password Security"),
]


def test_argon2_password_hasher_hashes_and_verifies_password() -> None:
    hasher = Argon2PasswordHasher()
    password_hash = hasher.hash("correct horse battery staple")

    assert password_hash.value.startswith("$argon2id$")
    assert hasher.verify("correct horse battery staple", password_hash)
    assert not hasher.verify("incorrect password", password_hash)
    assert not hasher.needs_rehash(password_hash)
