import re
from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar, NewType, final, override
from uuid import UUID

from src.contexts.identity.domain.errors import InvalidUsernameError
from src.shared.domain.value_object import ValueObject

UserId = NewType("UserId", UUID)


class AccountStatus(StrEnum):
    PENDING_ACTIVATION = "pending_activation"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


@final
@dataclass(frozen=True, slots=True)
class Username(ValueObject):
    value: str

    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(r"^[a-z][a-z0-9_]{2,31}$")

    @override
    def _validate(self) -> None:
        if not isinstance(self.value, str) or self._PATTERN.fullmatch(self.value) is None:
            message = (
                "Username must contain 3-32 lowercase letters, digits, or underscores."
            )
            raise InvalidUsernameError(message)
