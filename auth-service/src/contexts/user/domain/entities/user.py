from dataclasses import dataclass
from typing import final

from src.contexts.user.domain.value_objects.email_address import EmailAddress
from src.contexts.user.domain.value_objects.password_hash import PasswordHash
from src.contexts.user.domain.value_objects.user_attributes import (
    AccountStatus,
    DisplayName,
    Username,
    VerificationToken,
)
from src.contexts.user.domain.value_objects.user_id import UserId
from src.shared.domain.aggregate import Aggregate


@final
@dataclass(
    eq=False,
    kw_only=True,
)
class User(Aggregate[UserId]):
    email: EmailAddress
    username: Username
    display_name: DisplayName
    account_status: AccountStatus
    verification_token: VerificationToken
    password_hash: PasswordHash
