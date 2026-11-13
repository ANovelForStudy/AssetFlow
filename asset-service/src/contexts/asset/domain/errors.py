"""Domain-specific errors raised by asset operations."""

from src.shared.domain.error import DomainError, DomainFieldError


class AssetDomainError(DomainError):
    """Base error for the asset bounded context."""


class InvalidAssetFieldError(AssetDomainError, DomainFieldError):
    """Raised when an asset value object violates its invariant."""


class InvalidAssetStateError(AssetDomainError):
    """Raised when an asset status transition is not allowed."""
