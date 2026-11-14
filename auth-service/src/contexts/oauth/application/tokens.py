"""OAuth authorization-code and rotating refresh-token workflows."""

import secrets

from src.contexts.identity.application.contracts import IdentityRepository
from src.contexts.oauth.application.contracts import (
    GrantRepository,
    TokenPair,
    TokenSigner,
)
from src.contexts.oauth.domain.pkce import fingerprint


class Tokens:
    """Exchange grants for credentials; retain current authorization on refresh."""

    def __init__(
        self,
        grants: GrantRepository,
        identities: IdentityRepository,
        signer: TokenSigner,
    ) -> None:
        self._grants = grants
        self._identities = identities
        self._signer = signer

    async def exchange(
        self,
        *,
        code: str,
        client_id: str,
        redirect_uri: str,
        verifier: str,
    ) -> TokenPair:
        """Redeem a single-use PKCE code and start a device session."""
        user_id = await self._grants.redeem_code(
            fingerprint(code),
            client_id,
            redirect_uri,
            verifier,
        )
        principal = await self._identities.principal(user_id)
        refresh = secrets.token_urlsafe(48)
        session_id = await self._grants.create_session(user_id, fingerprint(refresh))
        return TokenPair(self._signer.issue(principal, session_id), refresh)

    async def refresh(self, refresh: str) -> TokenPair:
        """Replace a refresh token without extending the session lifetime."""
        replacement = secrets.token_urlsafe(48)
        user_id, session_id = await self._grants.rotate(
            fingerprint(refresh),
            fingerprint(replacement),
        )
        principal = await self._identities.principal(user_id)
        return TokenPair(self._signer.issue(principal, session_id), replacement)
