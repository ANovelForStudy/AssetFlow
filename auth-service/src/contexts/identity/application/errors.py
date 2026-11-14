"""Application failures translated by HTTP adapters."""


class AuthenticationError(Exception):
    """Credentials or session are invalid."""


class RegistrationError(Exception):
    """Registration cannot be completed."""
