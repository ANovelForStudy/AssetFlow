from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import final

from src.contexts.oauth.domain.errors import (
    InvalidClientConfigurationError,
    InvalidGrantError,
    UnauthorizedScopeError,
)
from src.contexts.oauth.domain.value_objects import OAuthClientId, RedirectUri, Scope
from src.contexts.user.domain.value_objects.password_hash import PasswordHash
from src.shared.domain.aggregate import Aggregate


class OAuthClientType(StrEnum):
    PUBLIC = "public"
    CONFIDENTIAL = "confidential"


@final
@dataclass(eq=False, kw_only=True)
class OAuthClient(Aggregate[OAuthClientId]):
    name: str
    client_type: OAuthClientType
    client_secret_hash: PasswordHash | None = None
    redirect_uris: set[RedirectUri] = field(default_factory=set)
    allowed_scopes: set[Scope] = field(default_factory=set)
    is_active: bool = True

    def __post_init__(self) -> None:
        super().__post_init__()

        if not self.name.strip():
            message = "OAuth client name cannot be empty."
            raise InvalidClientConfigurationError(message)

        if (
            self.client_type is OAuthClientType.CONFIDENTIAL
            and self.client_secret_hash is None
        ):
            message = "A confidential OAuth client requires a client-secret hash."
            raise InvalidClientConfigurationError(message)

        if (
            self.client_type is OAuthClientType.PUBLIC
            and self.client_secret_hash is not None
        ):
            message = "A public OAuth client must not have a client-secret hash."
            raise InvalidClientConfigurationError(message)

    def permits_redirect_uri(self, redirect_uri: RedirectUri) -> bool:
        return self.is_active and redirect_uri in self.redirect_uris

    def validate_scopes(self, scopes: frozenset[Scope]) -> None:
        if not self.is_active or not scopes.issubset(self.allowed_scopes):
            message = "OAuth client is inactive or requested scopes are not allowed."
            raise UnauthorizedScopeError(message)


@final
@dataclass(frozen=True, slots=True)
class AuthorizationGrant:
    client_id: OAuthClientId
    subject: str
    redirect_uri: RedirectUri
    scopes: frozenset[Scope]
    expires_at: datetime
    used: bool = False

    def redeem(
        self, *, now: datetime, client_id: OAuthClientId, redirect_uri: RedirectUri
    ) -> AuthorizationGrant:
        if self.used or now >= self.expires_at:
            message = "Authorization grant has expired or has already been redeemed."
            raise InvalidGrantError(message)
        if client_id != self.client_id or redirect_uri != self.redirect_uri:
            message = (
                "Authorization grant does not belong to this OAuth client "
                "or redirect URI."
            )
            raise InvalidGrantError(message)
        return AuthorizationGrant(
            client_id=self.client_id,
            subject=self.subject,
            redirect_uri=self.redirect_uri,
            scopes=self.scopes,
            expires_at=self.expires_at,
            used=True,
        )
