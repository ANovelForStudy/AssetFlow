import re
from dataclasses import dataclass
from typing import ClassVar, NewType, final, override
from uuid import UUID

from src.contexts.access_control.domain.errors import (
    InvalidPermissionError,
    InvalidRoleNameError,
)
from src.shared.domain.value_object import ValueObject

RoleId = NewType("RoleId", UUID)


@final
@dataclass(frozen=True, slots=True)
class Permission(ValueObject):
    """An allow-list capability expressed as `resource:action`."""

    value: str

    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        r"^[a-z][a-z0-9_-]{0,62}:[a-z][a-z0-9_-]{0,62}$",
    )

    @override
    def _validate(self) -> None:
        if not isinstance(self.value, str) or self._PATTERN.fullmatch(self.value) is None:
            message = "Permission must use the canonical 'resource:action' form."
            raise InvalidPermissionError(message)

    @property
    def resource(self) -> str:
        return self.value.split(":", maxsplit=1)[0]

    @property
    def action(self) -> str:
        return self.value.split(":", maxsplit=1)[1]


@final
@dataclass(frozen=True, slots=True)
class RoleName(ValueObject):
    value: str

    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(r"^[a-z][a-z0-9_-]{2,62}$")

    @override
    def _validate(self) -> None:
        if not isinstance(self.value, str) or self._PATTERN.fullmatch(self.value) is None:
            message = (
                "Role name must contain 3-63 lowercase letters, "
                "digits, hyphens, or underscores."
            )
            raise InvalidRoleNameError(message)
