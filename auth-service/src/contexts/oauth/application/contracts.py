"""Persistence and signing ports for OAuth workflows."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from src.contexts.identity.application.contracts import Principal


@dataclass(frozen=True, slots=True)
class CodeGrant:
    """A short-lived authorization code bound to one public client."""

    digest: str
    user_id: UUID
    client_id: str
    redirect_uri: str
    challenge: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class TokenPair:
    """Fresh credentials with an absolute refresh-session lifetime."""

    access_token: str
    refresh_token: str
    expires_in: int = 300


class GrantRepository(Protocol):
    """Atomic authorization-code redemption and refresh rotation."""

    async def save_code(self, grant: CodeGrant) -> None:
        """Persist a code fingerprint."""
        ...

    async def redeem_code(
        self,
        digest: str,
        client_id: str,
        redirect_uri: str,
        verifier: str,
    ) -> UUID:
        """Atomically validate and consume a code, returning its subject."""
        ...

    async def create_session(self, user_id: UUID, token_hash: str) -> UUID:
        """Create a refresh family and return its identifier."""
        ...

    async def rotate(self, previous: str, replacement: str) -> tuple[UUID, UUID]:
        """Rotate atomically; revoke a family if an old token is reused."""
        ...

    async def revoke(self, token_hash: str) -> None:
        """Revoke the entire family referenced by a refresh fingerprint."""
        ...

    async def active(self, session_id: UUID, user_id: UUID) -> bool:
        """Check session revocation and absolute expiration."""
        ...


class TokenSigner(Protocol):
    """Sign access credentials without exposing private key material."""

    def issue(self, principal: Principal, session_id: UUID) -> str:
        """Sign a short-lived JWT for an active identity."""
        ...
