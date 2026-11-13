from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import ClassVar, NewType, final
from urllib.parse import urlparse
from uuid import UUID

from src.contexts.oauth.domain.errors import (
    InvalidRedirectUriError,
    InvalidScopeError,
    InvalidTokenClaimsError,
)
from src.shared.domain.value_object import ValueObject

OAuthClientId = NewType("OAuthClientId", UUID)


@final
@dataclass(frozen=True, slots=True)
class Scope(ValueObject):
    value: str

    _PATTERN: ClassVar[re.Pattern[str]] = re.compile(r"^[a-z][a-z0-9._-]{0,62}$")

    def _validate(self) -> None:
        if not isinstance(self.value, str) or self._PATTERN.fullmatch(self.value) is None:
            message = "Scope must contain 1-63 lowercase letters, digits, dots, hyphens, or underscores."
            raise InvalidScopeError(message)


@final
@dataclass(frozen=True, slots=True)
class RedirectUri(ValueObject):
    value: str

    def _validate(self) -> None:
        if not isinstance(self.value, str):
            message = "Redirect URI must be a string."
            raise InvalidRedirectUriError(message)

        parsed = urlparse(self.value)
        is_loopback = parsed.hostname in {"127.0.0.1", "::1", "localhost"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and is_loopback):
            message = "Redirect URI must use HTTPS, except for a loopback URI."
            raise InvalidRedirectUriError(message)

        if not parsed.netloc or parsed.fragment:
            message = "Redirect URI must have a host and must not contain a fragment."
            raise InvalidRedirectUriError(message)


@final
@dataclass(frozen=True, slots=True)
class TokenLifetime(ValueObject):
    value: timedelta

    _MAXIMUM: ClassVar[timedelta] = timedelta(hours=1)

    def _validate(self) -> None:
        if not isinstance(self.value, timedelta) or not timedelta() < self.value <= self._MAXIMUM:
            message = "Access-token lifetime must be greater than zero and no more than one hour."
            raise InvalidTokenClaimsError(message)


@final
@dataclass(frozen=True, slots=True)
class AccessTokenClaims(ValueObject):
    subject: str
    audience: str
    issued_at: datetime
    expires_at: datetime
    scopes: frozenset[Scope]
    permissions: frozenset[str]

    def _validate(self) -> None:
        if not self.subject or not self.audience:
            message = "Token subject and audience cannot be empty."
            raise InvalidTokenClaimsError(message)
        if self.issued_at.tzinfo is None or self.expires_at.tzinfo is None:
            message = "Token timestamps must be timezone-aware."
            raise InvalidTokenClaimsError(message)
        if self.expires_at <= self.issued_at:
            message = "Token expiry must be later than issue time."
            raise InvalidTokenClaimsError(message)
        if self.expires_at - self.issued_at > TokenLifetime._MAXIMUM:
            message = "Access-token lifetime must not exceed one hour."
            raise InvalidTokenClaimsError(message)

    @classmethod
    def issue(
        cls,
        *,
        subject: str,
        audience: str,
        scopes: frozenset[Scope],
        permissions: frozenset[str],
        lifetime: TokenLifetime,
        now: datetime,
    ) -> AccessTokenClaims:
        issued_at = now.astimezone(UTC)
        return cls(
            subject=subject,
            audience=audience,
            issued_at=issued_at,
            expires_at=issued_at + lifetime.value,
            scopes=scopes,
            permissions=permissions,
        )
