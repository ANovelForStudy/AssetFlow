from typing import Protocol

from src.contexts.oauth.domain.entities import AuthorizationGrant, OAuthClient
from src.contexts.oauth.domain.value_objects import OAuthClientId
from src.contexts.oauth.domain.value_objects import AccessTokenClaims


class AccessTokenIssuer(Protocol):
    """Infrastructure boundary for signing and serializing an access token."""

    def issue(self, claims: AccessTokenClaims) -> str: ...


class OAuthClientRepository(Protocol):
    """Persistence boundary for registered OAuth clients."""

    async def get(self, client_id: OAuthClientId) -> OAuthClient | None: ...

    async def save(self, client: OAuthClient) -> None: ...


class AuthorizationGrantRepository(Protocol):
    """Persistence boundary for short-lived single-use authorization grants."""

    async def save(self, grant_id: str, grant: AuthorizationGrant) -> None: ...

    async def consume(self, grant_id: str) -> AuthorizationGrant | None: ...
