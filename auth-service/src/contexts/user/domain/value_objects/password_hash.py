import re
from dataclasses import dataclass
from typing import ClassVar, final, override

from src.contexts.user.domain.errors import InvalidPasswordHashError
from src.shared.domain.value_object import ValueObject


@final
@dataclass(frozen=True, slots=True)
class PasswordHash(ValueObject):
    """An encoded Argon2id password hash safe to persist."""

    value: str

    _PHC_PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"^\$argon2id\$v=19\$m=(?P<memory_cost>[1-9]\d*),"
        r"t=(?P<time_cost>[1-9]\d*),p=(?P<parallelism>[1-9]\d*)"
        r"\$(?P<salt>[A-Za-z0-9+/]+)\$(?P<digest>[A-Za-z0-9+/]+)$"
    )

    @override
    def _validate(self) -> None:
        if not self.value:
            message = "Password hash cannot be empty."
            raise InvalidPasswordHashError(message)

        if self._PHC_PATTERN.fullmatch(self.value) is None:
            message = "Password hash must be an encoded Argon2id PHC string."
            raise InvalidPasswordHashError(message)

    @override
    def __repr__(self) -> str:
        return f"{type(self).__name__}(value=<redacted>)"
