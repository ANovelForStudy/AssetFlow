from dataclasses import dataclass
from typing import final, override

from email_validator import EmailNotValidError, validate_email

from src.contexts.user.domain.errors import (
    InvalidEmailAddressFormatError,
    NonNormalizedEmailAddressError,
)
from src.shared.domain.value_object import ValueObject


@final
@dataclass(
    frozen=True,
    slots=True,
)
class EmailAddress(ValueObject):
    value: str

    @override
    def _validate(self) -> None:
        try:
            valid = validate_email(
                self.value,
                check_deliverability=False,
            )
        except EmailNotValidError as e:
            message = f"Invalid email format: {self.value}"

            raise InvalidEmailAddressFormatError(message) from e

        if valid.normalized != self.value:
            message = (
                f"Email must be in normalized form: expected {valid.normalized}, "
                f"got {self.value}"
            )

            raise NonNormalizedEmailAddressError(message)
