from dataclasses import dataclass, field
from typing import final

from src.contexts.access_control.domain.value_objects import RoleId
from src.contexts.identity.domain.errors import (
    DisabledAccountError,
    InvalidAccountStateTransitionError,
)
from src.contexts.identity.domain.value_objects import AccountStatus, UserId, Username
from src.contexts.user.domain.value_objects.email_address import EmailAddress
from src.contexts.user.domain.value_objects.password_hash import PasswordHash
from src.shared.domain.aggregate import Aggregate


@final
@dataclass(eq=False, kw_only=True)
class User(Aggregate[UserId]):
    email: EmailAddress
    username: Username
    password_hash: PasswordHash
    status: AccountStatus = AccountStatus.PENDING_ACTIVATION
    role_ids: set[RoleId] = field(default_factory=set)

    def activate(self) -> None:
        if self.status is AccountStatus.DEACTIVATED:
            message = "A deactivated account cannot be activated."
            raise InvalidAccountStateTransitionError(message)
        self.status = AccountStatus.ACTIVE

    def suspend(self) -> None:
        if self.status is AccountStatus.DEACTIVATED:
            message = "A deactivated account cannot be suspended."
            raise InvalidAccountStateTransitionError(message)
        self.status = AccountStatus.SUSPENDED

    def deactivate(self) -> None:
        self.status = AccountStatus.DEACTIVATED

    def change_password(self, password_hash: PasswordHash) -> None:
        self.require_active()
        self.password_hash = password_hash

    def require_active(self) -> None:
        if self.status is not AccountStatus.ACTIVE:
            message = "An active account is required for this operation."
            raise DisabledAccountError(message)

    def assign_role(self, role_id: RoleId) -> None:
        self.role_ids.add(role_id)

    def remove_role(self, role_id: RoleId) -> None:
        self.role_ids.discard(role_id)
