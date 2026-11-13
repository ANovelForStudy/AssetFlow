from src.shared.domain.error import DomainError, DomainFieldError


class OAuthDomainError(DomainError):
    """Base error for the OAuth subdomain."""


class InvalidRedirectUriError(DomainFieldError):
    """Raised when a redirect URI is not safe for an OAuth client."""


class InvalidScopeError(DomainFieldError):
    """Raised when an OAuth scope is not in canonical form."""


class InvalidTokenClaimsError(DomainFieldError):
    """Raised when a JWT claim set violates the token policy."""


class InvalidGrantError(OAuthDomainError):
    """Raised when an authorization grant cannot be redeemed."""


class UnauthorizedScopeError(OAuthDomainError):
    """Raised when a client or user requests an unapproved scope."""


class InvalidClientConfigurationError(OAuthDomainError):
    """Raised when an OAuth client violates its type-specific configuration."""
