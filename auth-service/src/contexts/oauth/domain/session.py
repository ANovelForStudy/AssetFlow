"""Refresh-token family invariants independent of storage and transport."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.contexts.oauth.domain.errors import InvalidGrantError


@dataclass(frozen=True, slots=True)
class RefreshSession:
    """One device session with an absolute lifetime and rotating secret."""

    id: UUID
    user_id: UUID
    token_hash: str
    expires_at: datetime
    revoked: bool = False

    def require_active(self, now: datetime) -> None:
        """Reject revoked and expired sessions."""
        if self.revoked or now >= self.expires_at:
            message = "Session expired or revoked"
            raise InvalidGrantError(message)
