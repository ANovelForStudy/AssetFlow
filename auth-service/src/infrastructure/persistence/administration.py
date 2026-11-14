"""Persist role definitions and assignments with protected system roles."""

from uuid import UUID

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.access_control.application.contracts import RoleView, UserView
from src.infrastructure.persistence.models.role import MembershipRecord, RoleRecord
from src.infrastructure.persistence.models.user import UserRecord


class AdministrationStore:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def roles(self) -> list[RoleView]:
        records = await self._session.scalars(
            select(RoleRecord).order_by(RoleRecord.name)
        )
        return [
            RoleView(role.name, tuple(sorted(role.permissions)), role.system)
            for role in records
        ]

    async def users(self) -> list[UserView]:
        users = await self._session.scalars(
            select(UserRecord).order_by(UserRecord.username).limit(100)
        )
        result: list[UserView] = []
        for user in users:
            roles = await self._session.scalars(
                select(MembershipRecord.role).where(MembershipRecord.user_id == user.id),
            )
            result.append(
                UserView(
                    user.id, user.email, user.username, user.active, tuple(sorted(roles))
                )
            )
        return result

    async def save_role(self, name: str, permissions: frozenset[str]) -> None:
        record = await self._session.get(RoleRecord, name, with_for_update=True)
        if record is not None and record.system:
            message = "System roles cannot be modified"
            raise ValueError(message)
        if record is None:
            self._session.add(
                RoleRecord(name=name, permissions=sorted(permissions), system=False)
            )
        else:
            record.permissions = sorted(permissions)
        await self._session.commit()

    async def assign(self, user_id: UUID, roles: tuple[str, ...]) -> None:
        # Serialize administrative membership updates, including the last-admin check.
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(:key)"), {"key": 91_827}
        )
        user = await self._session.get(UserRecord, user_id)
        known = set(await self._session.scalars(select(RoleRecord.name)))
        if user is None or not set(roles).issubset(known):
            message = "Unknown user or role"
            raise ValueError(message)
        admins = set(
            await self._session.scalars(
                select(MembershipRecord.user_id).where(MembershipRecord.role == "admin"),
            )
        )
        if admins == {user_id} and "admin" not in roles:
            message = "The last administrator cannot lose the admin role"
            raise ValueError(message)
        await self._session.execute(
            delete(MembershipRecord).where(MembershipRecord.user_id == user_id)
        )
        self._session.add_all(
            MembershipRecord(user_id=user_id, role=role) for role in set(roles)
        )
        await self._session.commit()
