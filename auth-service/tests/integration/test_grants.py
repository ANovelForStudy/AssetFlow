"""Real PostgreSQL transactions verify single-use grants and refresh replay handling."""

import os
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import allure
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from testcontainers.community.postgres import PostgresContainer

from src.contexts.oauth.application.contracts import CodeGrant
from src.contexts.oauth.domain.errors import InvalidGrantError
from src.contexts.oauth.domain.pkce import challenge
from src.infrastructure.persistence.administration import AdministrationStore
from src.infrastructure.persistence.grants import GrantStore
from src.infrastructure.persistence.identity import IdentityStore
from src.infrastructure.persistence.models.base import Base
from src.infrastructure.persistence.models.role import MembershipRecord, RoleRecord
from src.infrastructure.persistence.models.user import UserRecord
from src.setup.bootstrap import bootstrap

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("OAuth and Token Lifecycle"),
    pytest.mark.skipif(
        os.getenv("RUN_CONTAINER_TESTS") != "1",
        reason="Set RUN_CONTAINER_TESTS=1 to start PostgreSQL via testcontainers",
    ),
]


@pytest.fixture(scope="module")
def postgres() -> Iterator[str]:
    url = os.getenv("ASSETFLOW_CI_POSTGRES_URL")
    if url is not None:
        yield url
        return
    with PostgresContainer("postgres:17-alpine", driver="asyncpg") as database:
        yield database.get_connection_url()


@pytest.fixture()
async def database(postgres: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(postgres)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        yield async_sessionmaker(engine, expire_on_commit=False)
    finally:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest.mark.asyncio()
@pytest.mark.parametrize("role", ("viewer", "member", "admin"))
async def test_provisioned_account_has_exactly_requested_role(
    database: async_sessionmaker[AsyncSession],
    postgres: str,
    monkeypatch: pytest.MonkeyPatch,
    role: str,
) -> None:
    email = f"provision-{uuid4().hex}@example.com"
    monkeypatch.setenv("AUTH_DATABASE_URL", postgres)

    await bootstrap(email, "Local-test-password-123", role=role)

    async with database() as session:
        store = IdentityStore(session)
        user = await store.find_by_email(email)
        assert user is not None
        principal = await store.principal(user.id)
        assert principal.roles == (role,)
    with pytest.raises(ValueError, match="already exists"):
        await bootstrap(email, "Replacement-password-123", role="admin")


@pytest.mark.asyncio()
async def test_reusing_refresh_token_revokes_the_entire_session(
    database: async_sessionmaker[AsyncSession],
) -> None:
    user_id = uuid4()
    async with database() as session:
        session.add(
            UserRecord(
                id=user_id,
                email=f"{user_id}@example.com",
                username=user_id.hex[:20],
                active=True,
            )
        )
        await session.commit()
        store = GrantStore(session)
        session_id = await store.create_session(user_id, user_id.hex)
        await store.rotate(user_id.hex, "replacement-" + user_id.hex)

        with pytest.raises(InvalidGrantError):
            await store.rotate(user_id.hex, "replay-" + user_id.hex)

        assert not await store.active(session_id, user_id)


@pytest.mark.asyncio()
async def test_authorization_code_can_only_be_exchanged_once(
    database: async_sessionmaker[AsyncSession],
) -> None:
    user_id = uuid4()
    verifier = "v" * 43
    async with database() as session:
        session.add(
            UserRecord(
                id=user_id,
                email=f"{user_id}@example.com",
                username=user_id.hex[:20],
                active=True,
            )
        )
        await session.commit()
        store = GrantStore(session)
        await store.save_code(
            CodeGrant(
                user_id.hex,
                user_id,
                "web",
                "http://localhost/callback",
                challenge(verifier),
                datetime.now(UTC) + timedelta(minutes=1),
            )
        )

        result = await store.redeem_code(
            user_id.hex, "web", "http://localhost/callback", verifier
        )

        assert result == user_id
        with pytest.raises(InvalidGrantError):
            await store.redeem_code(
                user_id.hex, "web", "http://localhost/callback", verifier
            )


@pytest.mark.asyncio()
async def test_last_administrator_cannot_be_removed(
    database: async_sessionmaker[AsyncSession],
) -> None:
    user_id = uuid4()
    async with database() as session:
        session.add(RoleRecord(name="admin", permissions=["users:manage"], system=True))
        session.add(
            UserRecord(
                id=user_id,
                email=f"{user_id}@example.com",
                username=user_id.hex[:20],
                active=True,
            )
        )
        await session.flush()
        session.add(MembershipRecord(user_id=user_id, role="admin"))
        await session.commit()
        store = AdministrationStore(session)

        with pytest.raises(ValueError, match="last administrator"):
            await store.assign(user_id, ())

        await session.rollback()
        membership = await session.get(MembershipRecord, (user_id, "admin"))
        assert membership is not None
