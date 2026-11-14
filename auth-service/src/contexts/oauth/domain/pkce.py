"""PKCE S256 verification and opaque-token fingerprints."""

import base64
import hashlib
import hmac
import re

from src.contexts.oauth.domain.errors import InvalidGrantError

VERIFIER_PATTERN = re.compile(r"^[A-Za-z0-9._~-]{43,128}$")
CHALLENGE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")


def fingerprint(value: str) -> str:
    """Hash an unpredictable opaque token for storage."""
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def challenge(verifier: str) -> str:
    """Compute the RFC 7636 S256 challenge for a validated verifier."""
    if VERIFIER_PATTERN.fullmatch(verifier) is None:
        message = "Invalid PKCE verifier"
        raise InvalidGrantError(message)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def verify(verifier: str, expected: str) -> None:
    """Reject a verifier that does not match the bound challenge."""
    if not hmac.compare_digest(challenge(verifier), expected):
        message = "Invalid PKCE verifier"
        raise InvalidGrantError(message)
