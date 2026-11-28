from typing import cast

import allure
import pytest

from src.contexts.user.domain.errors import InvalidPasswordHashError
from src.contexts.user.domain.value_objects.password_hash import PasswordHash

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("Password Security"),
]


@pytest.mark.parametrize(
    "value",
    (
        None,
        "",
        "a password accidentally stored as a hash",
        "$argon2i$v=19$m=65536,t=3,p=4$c2FsdA$ZGlnZXN0",
        "$argon2id$v=16$m=65536,t=3,p=4$c2FsdA$ZGlnZXN0",
        "$argon2id$v=19$m=0,t=3,p=4$c2FsdA$ZGlnZXN0",
        "$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$not-a-base64-digest",
    ),
)
def test_password_hash_must_be_an_argon2id_phc_string(value: object) -> None:
    with pytest.raises(InvalidPasswordHashError):
        PasswordHash(value=cast("str", value))


def test_password_hash_redacts_its_value_in_repr() -> None:
    password_hash = PasswordHash(
        value="$argon2id$v=19$m=65536,t=3,p=4$c2FsdHNhbHQ$ZGlnZXN0ZGlnZXN0",
    )

    assert repr(password_hash) == "PasswordHash(value=<redacted>)"
