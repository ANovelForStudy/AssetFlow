from src.shared.domain.error import DomainError, DomainFieldError


class UserDomainError(DomainError):
    """Base error for the user domain."""


class InvalidEmailAddressError(DomainFieldError):
    """Raised when user email address is invalid."""


class InvalidEmailAddressFormatError(InvalidEmailAddressError):
    """Raised when the email address does not match the expected format."""


class NonNormalizedEmailAddressError(InvalidEmailAddressError):
    """Raised when the email address is valid but not in canonical form."""
