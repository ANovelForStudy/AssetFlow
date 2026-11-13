"""Exception hierarchy for application and domain invariants."""


class ApplicationError(Exception):
    """Base exception raised by the application."""


class DomainError(ApplicationError):
    """Base exception raised when a domain invariant is violated."""


class DomainFieldError(DomainError):
    """Raised when a domain value object receives an invalid field value."""


class InconsistentTimeError(DomainFieldError):
    """Raised when an entity has an update time before its creation time."""
