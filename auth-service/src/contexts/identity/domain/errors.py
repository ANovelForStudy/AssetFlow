from src.shared.domain.error import DomainError, DomainFieldError


class IdentityDomainError(DomainError):
    """Base error for the identity subdomain."""


class InvalidUsernameError(DomainFieldError):
    """Raised when a username is not in canonical form."""


class InvalidAccountStateTransitionError(IdentityDomainError):
    """Raised when an account state change is not allowed."""


class DisabledAccountError(IdentityDomainError):
    """Raised when an action requires an enabled account."""
