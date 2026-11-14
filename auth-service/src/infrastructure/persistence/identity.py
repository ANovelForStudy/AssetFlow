"""SQLAlchemy adapter for password identities and effective permissions."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.identity.application.contracts import Principal
from src.contexts.identity.application.errors import (
    AuthenticationError,
    RegistrationError,
)
from src.contexts.identity.domain.entities import User
from src.contexts.identity.domain.value_objects import AccountStatus, UserId, Username
from src.contexts.user.domain.value_objects.email_address import EmailAddress
from src.contexts.user.domain.value_objects.password_hash import PasswordHash
from src.infrastructure.persistence.models.role import MembershipRecord, RoleRecord
from src.infrastructure.persistence.models.user import UserRecord


class IdentityStore:
    """Persist identity changes within a request-owned database session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_email(self, email: str) -> User | None:
        record = await self._session.scalar(
            select(UserRecord).where(UserRecord.email == email)
        )
        if record is None or record.password_hash is None:
            return None
        return User(
            id=UserId(record.id),
            email=EmailAddress(record.email),
            username=Username(record.username),
            password_hash=PasswordHash(record.password_hash),
            status=AccountStatus.ACTIVE if record.active else AccountStatus.SUSPENDED,
        )

    async def add(self, user: User) -> None:
        self._session.add(
            UserRecord(
                id=user.id,
                email=user.email.value,
                username=user.username.value,
                password_hash=user.password_hash.value,
                active=True,
            )
        )
        try:
            await self._session.flush()
            self._session.add(MembershipRecord(user_id=user.id, role="member"))
            await self._session.commit()
        except IntegrityError as error:
            await self._session.rollback()
            message = "Registration could not be completed"
            raise RegistrationError(message) from error

    async def update_password(self, user: User) -> None:
        record = await self._session.get(UserRecord, user.id)
        if record is None:
            message = "Invalid credentials"
            raise AuthenticationError(message)
        record.password_hash = user.password_hash.value
        await self._session.commit()

    async def principal(self, user_id: UUID) -> Principal:
        record = await self._session.get(UserRecord, user_id)
        if record is None or not record.active:
            message = "Inactive identity"
            raise AuthenticationError(message)
        roles = (
            await self._session.scalars(
                select(RoleRecord)
                .join(MembershipRecord)
                .where(MembershipRecord.user_id == user_id),
            )
        ).all()
        return Principal(
            record.id,
            record.email,
            record.username,
            frozenset(permission for role in roles for permission in role.permissions),
            tuple(sorted(role.name for role in roles)),
        )
