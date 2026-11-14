"""Atomic PostgreSQL OAuth grant adapter."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.oauth.application.contracts import CodeGrant
from src.contexts.oauth.domain.errors import InvalidGrantError
from src.contexts.oauth.domain.pkce import verify
from src.infrastructure.persistence.models.code import CodeRecord
from src.infrastructure.persistence.models.session import RefreshRecord, SessionRecord


class GrantStore:
    """Serialize code redemption and token rotation using row locks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_code(self, grant: CodeGrant) -> None:
        self._session.add(
            CodeRecord(
                digest=grant.digest,
                user_id=grant.user_id,
                client_id=grant.client_id,
                redirect_uri=grant.redirect_uri,
                challenge=grant.challenge,
                expires_at=grant.expires_at,
            )
        )
        await self._session.commit()

    async def redeem_code(
        self,
        digest: str,
        client_id: str,
        redirect_uri: str,
        verifier: str,
    ) -> UUID:
        record = await self._session.scalar(
            select(CodeRecord).where(CodeRecord.digest == digest).with_for_update(),
        )
        if (
            record is None
            or record.expires_at <= datetime.now(UTC)
            or record.client_id != client_id
            or record.redirect_uri != redirect_uri
        ):
            message = "Invalid authorization code"
            raise InvalidGrantError(message)
        verify(verifier, record.challenge)
        user_id = record.user_id
        await self._session.delete(record)
        await self._session.commit()
        return user_id

    async def create_session(self, user_id: UUID, token_hash: str) -> UUID:
        session_id = uuid4()
        self._session.add(
            SessionRecord(
                id=session_id,
                user_id=user_id,
                expires_at=datetime.now(UTC) + timedelta(days=7),
            )
        )
        await self._session.flush()
        self._session.add(RefreshRecord(digest=token_hash, session_id=session_id))
        await self._session.commit()
        return session_id

    async def rotate(self, previous: str, replacement: str) -> tuple[UUID, UUID]:
        token = await self._session.scalar(
            select(RefreshRecord)
            .where(RefreshRecord.digest == previous)
            .with_for_update(),
        )
        if token is None:
            message = "Invalid refresh token"
            raise InvalidGrantError(message)
        family = await self._session.scalar(
            select(SessionRecord)
            .where(SessionRecord.id == token.session_id)
            .with_for_update(),
        )
        if family is None or family.revoked or family.expires_at <= datetime.now(UTC):
            message = "Session expired or revoked"
            raise InvalidGrantError(message)
        if token.used:
            family.revoked = True
            await self._session.commit()
            message = "Refresh token reuse detected; session revoked"
            raise InvalidGrantError(message)
        token.used = True
        self._session.add(RefreshRecord(digest=replacement, session_id=family.id))
        await self._session.commit()
        return family.user_id, family.id

    async def revoke(self, token_hash: str) -> None:
        token = await self._session.get(RefreshRecord, token_hash)
        if token is not None:
            family = await self._session.get(SessionRecord, token.session_id)
            if family is not None:
                family.revoked = True
                await self._session.commit()

    async def active(self, session_id: UUID, user_id: UUID) -> bool:
        family = await self._session.get(SessionRecord, session_id)
        return bool(
            family is not None
            and family.user_id == user_id
            and not family.revoked
            and family.expires_at > datetime.now(UTC)
        )
