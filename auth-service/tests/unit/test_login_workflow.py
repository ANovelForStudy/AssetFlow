"""Authentication rejects inactive identities and upgrades obsolete hashes."""

from unittest.mock import AsyncMock, create_autospec
from uuid import uuid4

import allure
import pytest

from src.contexts.identity.application.contracts import IdentityRepository, Principal
from src.contexts.identity.application.errors import AuthenticationError
from src.contexts.identity.application.login import Login
from src.contexts.identity.domain.entities import User
from src.contexts.identity.domain.value_objects import AccountStatus, UserId, Username
from src.contexts.user.domain.ports.password_hasher import PasswordHasher
from src.contexts.user.domain.value_objects.email_address import EmailAddress
from src.contexts.user.domain.value_objects.password_hash import PasswordHash

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("Account Sign-In"),
]

HASH = PasswordHash("$argon2id$v=19$m=65536,t=3,p=4$c2FsdHNhbHQ$ZGlnZXN0ZGlnZXN0")


@pytest.mark.parametrize(
    "status",
    (
        None,
        AccountStatus.SUSPENDED,
        AccountStatus.DEACTIVATED,
        AccountStatus.PENDING_ACTIVATION,
    ),
)
async def test_inactive_or_unknown_identity_cannot_sign_in(
    status: AccountStatus | None,
) -> None:
    user = (
        None
        if status is None
        else User(
            id=UserId(uuid4()),
            email=EmailAddress("person@example.com"),
            username=Username("person"),
            password_hash=HASH,
            status=status,
        )
    )
    repository = create_autospec(IdentityRepository, instance=True)
    repository.find_by_email = AsyncMock(return_value=user)
    hasher = create_autospec(PasswordHasher, instance=True)
    hasher.verify.return_value = True
    login = Login(repository, hasher, HASH)

    with pytest.raises(AuthenticationError, match="Invalid credentials"):
        await login.execute(email="person@example.com", password="example password")

    hasher.verify.assert_called_once_with("example password", HASH)
    repository.principal.assert_not_awaited()
    repository.update_password.assert_not_awaited()


async def test_active_member_receives_current_permissions_after_hash_upgrade() -> None:
    user = User(
        id=UserId(uuid4()),
        email=EmailAddress("person@example.com"),
        username=Username("person"),
        password_hash=HASH,
        status=AccountStatus.ACTIVE,
    )
    principal = Principal(
        user.id, "person@example.com", "person", frozenset({"assets:read"}), ("member",)
    )
    repository = create_autospec(IdentityRepository, instance=True)
    repository.find_by_email.return_value = user
    repository.principal.return_value = principal
    hasher = create_autospec(PasswordHasher, instance=True)
    hasher.verify.return_value = True
    hasher.needs_rehash.return_value = True
    replacement = PasswordHash(
        "$argon2id$v=19$m=65536,t=4,p=4$c2FsdHNhbHQ$ZGlnZXN0ZGlnZXN0"
    )
    hasher.hash.return_value = replacement

    result = await Login(repository, hasher, HASH).execute(
        email=principal.email, password="example password"
    )

    assert result == principal
    assert user.password_hash == replacement
    repository.update_password.assert_awaited_once_with(user)
    repository.principal.assert_awaited_once_with(user.id)
