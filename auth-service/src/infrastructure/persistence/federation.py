"""Create or retrieve provider-linked users safely."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.identity.application.errors import AuthenticationError
from src.contexts.identity.application.federation import FederatedIdentity
from src.infrastructure.persistence.models.federation import FederationRecord
from src.infrastructure.persistence.models.role import MembershipRecord
from src.infrastructure.persistence.models.user import UserRecord


class FederationStore:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def resolve(self, identity: FederatedIdentity) -> UUID:
        record = await self._session.get(
            FederationRecord, (identity.provider, identity.subject)
        )
        if record is not None:
            return record.user_id
        existing = await self._session.scalar(
            select(UserRecord).where(UserRecord.email == identity.email)
        )
        if existing is not None:
            message = (
                "Use the existing sign-in method; automatic account linking is disabled"
            )
            raise AuthenticationError(message)
        user_id = uuid4()
        self._session.add(
            UserRecord(
                id=user_id,
                email=identity.email,
                username=f"{identity.provider}_{user_id.hex[:16]}",
                password_hash=None,
                active=True,
            )
        )
        try:
            await self._session.flush()
            self._session.add(
                FederationRecord(
                    provider=identity.provider, subject=identity.subject, user_id=user_id
                )
            )
            self._session.add(MembershipRecord(user_id=user_id, role="member"))
            await self._session.commit()
        except IntegrityError as error:
            await self._session.rollback()
            message = "Unable to create provider identity; try signing in again"
            raise AuthenticationError(message) from error
        return user_id
