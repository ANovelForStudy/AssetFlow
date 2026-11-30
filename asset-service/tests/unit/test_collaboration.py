"""Workspace isolation, scoped permissions and invitation lifecycle behavior."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import allure
import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.asset.domain.entities import Asset
from src.contexts.collaboration.application.catalog import CollectionCatalog
from src.contexts.collaboration.application.contracts import Collection, Invitation
from src.contexts.collaboration.application.service import Collaboration, valid_name
from src.contexts.collaboration.domain.roles import Role, require_assignment

pytestmark = [
    allure.epic("Asset Library"),
    allure.feature("Workspace Collaboration"),
]


@pytest.mark.parametrize("role", list(Role))
@pytest.mark.parametrize(
    "permission",
    [
        "assets:read",
        "assets:upload",
        "assets:delete",
        "collections:create",
        "members:manage",
    ],
)
def test_workspace_roles_grant_only_their_capabilities(
    role: Role, permission: str
) -> None:
    allowed = (
        permission == "assets:read"
        or (role != Role.VIEWER and permission != "members:manage")
        or (role in {Role.OWNER, Role.ADMIN})
    )

    if allowed:
        role.require(permission)
    else:
        with pytest.raises(PermissionError):
            role.require(permission)


@pytest.mark.parametrize("role", list(Role))
@pytest.mark.parametrize("desired", [*Role, None])
def test_owner_cannot_be_demoted_or_removed(role: Role, desired: Role | None) -> None:
    with pytest.raises(PermissionError):
        require_assignment(role, Role.OWNER, desired)


@pytest.mark.parametrize("desired", [Role.ADMIN, Role.OWNER])
def test_administrator_cannot_create_a_privileged_peer(desired: Role) -> None:
    with pytest.raises(PermissionError):
        require_assignment(Role.ADMIN, Role.VIEWER, desired)


@pytest.mark.parametrize("permission", ["assets:read", "assets:delete"])
async def test_removed_uploader_cannot_access_workspace_files(permission: str) -> None:
    actor = Actor(uuid4(), frozenset({permission, "assets:manage"}))
    asset = Mock(spec=Asset, id=uuid4(), owner_id=actor.id)
    repository = AsyncMock()
    repository.asset_collection.return_value = uuid4()
    repository.collection.return_value = Collection(uuid4(), uuid4(), "Design")
    repository.role.return_value = None

    with pytest.raises(PermissionError):
        await Collaboration(repository).require_asset(actor, asset, permission)


async def test_workspace_editor_can_edit_without_global_asset_management() -> None:
    actor = Actor(uuid4(), frozenset())
    asset = Mock(spec=Asset, id=uuid4(), owner_id=uuid4())
    repository = AsyncMock()
    repository.asset_collection.return_value = uuid4()
    repository.collection.return_value = Collection(uuid4(), uuid4(), "Design")
    repository.role.return_value = Role.EDITOR

    await Collaboration(repository).require_asset(actor, asset, "assets:delete")


@pytest.mark.parametrize("consumed", [True, False])
async def test_expired_or_consumed_invitation_cannot_add_members(
    *, consumed: bool
) -> None:
    repository = AsyncMock()
    repository.invitation.return_value = Invitation(
        uuid4(),
        uuid4(),
        Role.EDITOR,
        datetime.now(UTC) + timedelta(days=1 if consumed else -1),
        consumed=consumed,
    )

    with pytest.raises(ValueError, match="Invitation unavailable"):
        await Collaboration(repository).accept(Actor(uuid4(), frozenset()), "secret")

    repository.assign.assert_not_awaited()
    repository.commit.assert_not_awaited()


async def test_existing_member_cannot_use_invitation_to_change_role() -> None:
    repository = AsyncMock()
    repository.invitation.return_value = Invitation(
        uuid4(),
        uuid4(),
        Role.ADMIN,
        datetime.now(UTC) + timedelta(days=1),
        consumed=False,
    )
    repository.role.return_value = Role.VIEWER

    with pytest.raises(ValueError, match="Already a member"):
        await Collaboration(repository).accept(Actor(uuid4(), frozenset()), "secret")

    repository.assign.assert_not_awaited()


async def test_acceptance_rechecks_invitation_after_workspace_lock() -> None:
    repository = AsyncMock()
    repository.invitation.side_effect = [
        Invitation(
            uuid4(),
            uuid4(),
            Role.EDITOR,
            datetime.now(UTC) + timedelta(days=1),
            consumed=False,
        ),
        None,
    ]

    with pytest.raises(ValueError, match="Invitation unavailable"):
        await Collaboration(repository).accept(Actor(uuid4(), frozenset()), "secret")

    repository.lock.assert_awaited_once()
    repository.assign.assert_not_awaited()


async def test_invitation_storage_never_receives_the_plaintext_token() -> None:
    repository = AsyncMock()
    repository.role.return_value = Role.OWNER

    token = await Collaboration(repository).invite(
        Actor(uuid4(), frozenset()), uuid4(), Role.EDITOR
    )

    digest = repository.invite.call_args.args[1]
    assert digest != token
    assert len(digest) == 64
    repository.commit.assert_awaited_once()


async def test_nonmember_cannot_query_the_search_projection() -> None:
    repository, assets, search = AsyncMock(), AsyncMock(), AsyncMock()
    repository.collection.return_value = Collection(uuid4(), uuid4(), "Private")
    repository.role.return_value = None
    catalog = CollectionCatalog(Collaboration(repository), repository, assets, search)

    with pytest.raises(PermissionError):
        await catalog.execute(
            Actor(uuid4(), frozenset({"assets:manage"})), uuid4(), "secret", 10, 0
        )

    search.find_allowed.assert_not_awaited()
    assets.list_collection.assert_not_awaited()


async def test_collection_search_filters_before_pagination_and_rechecks_sql() -> None:
    repository, assets, search = AsyncMock(), AsyncMock(), AsyncMock()
    collection_id, allowed, unexpected = uuid4(), uuid4(), uuid4()
    repository.collection.return_value = Collection(collection_id, uuid4(), "Shared")
    repository.role.return_value = Role.VIEWER
    repository.identifiers.return_value = [allowed]
    search.find_allowed.return_value = [allowed, unexpected]
    authorised_assets: list[Asset] = []
    assets.list_collection.return_value = authorised_assets
    catalog = CollectionCatalog(Collaboration(repository), repository, assets, search)

    result = await catalog.execute(
        Actor(uuid4(), frozenset()), collection_id, "design", 10, 0
    )

    assert result == []
    search.find_allowed.assert_awaited_once_with([allowed], "design", 10, 0)
    assets.list_collection.assert_awaited_once_with(
        collection_id, [allowed, unexpected], 10, 0
    )


@pytest.mark.parametrize("name", ["", "  ", "x" * 101])
def test_workspace_names_must_be_meaningful_and_bounded(name: str) -> None:
    with pytest.raises(ValueError, match="Name must contain"):
        valid_name(name)
