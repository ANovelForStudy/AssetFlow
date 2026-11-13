from src.shared.domain.error import DomainError, DomainFieldError


class UserDomainError(DomainError):
    """Base error for the user domain."""


class InvalidEmailAddressError(DomainFieldError):
    """Base error for the email address validation problems."""


class InvalidEmailAddressFormatError(InvalidEmailAddressError):
    """Raised when the email address does not match the expected format."""


class NonNormalizedEmailAddressError(InvalidEmailAddressError):
    """Raised when the email address is valid but not in canonical form."""


class InvalidPasswordHashError(DomainFieldError):
    """Base error for the password hash validation problems."""


class WeakPasswordError(DomainFieldError):
    """Raised when the raw password is too weak."""
