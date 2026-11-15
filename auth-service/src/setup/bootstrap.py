"""Idempotent system-role seeding and explicit administrator provisioning."""

import argparse
import asyncio
import getpass
import os
from uuid import uuid4

from loguru import logger
from sqlalchemy import delete, select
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


async def bootstrap(
    email: str | None, password: str | None, *, role: str = "admin"
) -> None:
    """Seed system roles and provision a new identity without modifying existing users."""
    if role not in SYSTEM_ROLES:
        message = "Unknown system role"
        raise ValueError(message)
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
                message = "Identity already exists; use role administration"
                raise ValueError(message)
            if len(password) < MIN_PASSWORD_LENGTH:
                message = "Password must contain at least 12 characters"
                raise ValueError(message)
            principal = await Register(
                IdentityStore(session), Argon2PasswordHasher()
            ).execute(
                email=email,
                username=f"{role}_{uuid4().hex[:12]}",
                password=password,
            )
            await session.execute(
                delete(MembershipRecord).where(MembershipRecord.user_id == principal.id)
            )
            session.add(MembershipRecord(user_id=principal.id, role=role))
            await session.commit()
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed roles or create the first administrator"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--admin-email")
    group.add_argument(
        "--demo-prefix",
        help="Create PREFIX.viewer/member/admin@example.com with a prompted password",
    )
    args = parser.parse_args()
    password: str | None
    if args.demo_prefix:
        password = getpass.getpass("Password for the three local demo accounts: ")
        for role in SYSTEM_ROLES:
            email = f"{args.demo_prefix}.{role}@example.com"
            asyncio.run(bootstrap(email, password, role=role))
            logger.info("Created {}: {}", role, email)
    else:
        password = (
            getpass.getpass("Administrator password: ") if args.admin_email else None
        )
        asyncio.run(bootstrap(args.admin_email, password))


if __name__ == "__main__":
    main()
