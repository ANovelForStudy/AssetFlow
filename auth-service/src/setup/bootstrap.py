"""Idempotent system-role seeding and explicit administrator provisioning."""

import argparse
import asyncio
import getpass
import os

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.contexts.access_control.domain.catalogue import SYSTEM_ROLES
from src.contexts.identity.application.register import Register
from src.contexts.user.infrastructure.adapters.security.argon2_password_hasher import (
    Argon2PasswordHasher,
)
from src.infrastructure.persistence.identity import IdentityStore
from src.infrastructure.persistence.models.role import MembershipRecord, RoleRecord
from src.infrastructure.persistence.models.user import UserRecord

MIN_PASSWORD_LENGTH = 12


async def bootstrap(email: str | None, password: str | None) -> None:
    engine = create_async_engine(os.environ["AUTH_DATABASE_URL"])
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            for name, permissions in SYSTEM_ROLES.items():
                await session.execute(
                    insert(RoleRecord)
                    .values(
                        name=name,
                        permissions=sorted(permissions),
                        system=True,
                    )
                    .on_conflict_do_update(
                        index_elements=["name"],
                        set_={"permissions": sorted(permissions), "system": True},
                    )
                )
            await session.commit()
            if email is None or password is None:
                return
            existing = await session.scalar(
                select(UserRecord).where(UserRecord.email == email)
            )
            if existing is not None:
                message = "Administrator identity already exists; use role administration"
                raise ValueError(message)
            if len(password) < MIN_PASSWORD_LENGTH:
                message = "Administrator password must contain at least 12 characters"
                raise ValueError(message)
            principal = await Register(
                IdentityStore(session), Argon2PasswordHasher()
            ).execute(
                email=email,
                username="administrator",
                password=password,
            )
            session.add(MembershipRecord(user_id=principal.id, role="admin"))
            await session.commit()
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed roles or create the first administrator"
    )
    parser.add_argument("--admin-email")
    args = parser.parse_args()
    password = getpass.getpass("Administrator password: ") if args.admin_email else None
    asyncio.run(bootstrap(args.admin_email, password))


if __name__ == "__main__":
    main()
