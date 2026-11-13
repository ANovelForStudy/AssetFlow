from src.shared.domain.error import DomainError, DomainFieldError


class AccessControlDomainError(DomainError):
    """Base error for the access-control subdomain."""


class InvalidPermissionError(DomainFieldError):
    """Raised when a permission is not a canonical resource-action pair."""


class InvalidRoleNameError(DomainFieldError):
    """Raised when a role name is not in canonical form."""


class SystemRoleMutationError(AccessControlDomainError):
    """Raised when a protected system role is changed."""
