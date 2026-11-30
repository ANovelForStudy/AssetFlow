"""Workspace activity follows live membership and records real changes."""

from unittest.mock import AsyncMock
from uuid import uuid4

import allure
import pytest

from src.contexts.asset.application.access import Actor
from src.contexts.collaboration.application.activity import ActivityQuery
from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.domain.roles import Role

pytestmark = [allure.epic("Asset Library"), allure.feature("Workspace Activity")]


@pytest.mark.parametrize("role", [None, Role.VIEWER, Role.EDITOR])
async def test_workspace_activity_is_reserved_for_managers(role: Role | None) -> None:
    repository = AsyncMock()
    repository.role.return_value = role
    actor = Actor(uuid4(), frozenset({"assets:manage"}))
    service = Collaboration(repository)

    with pytest.raises(PermissionError):
        await service.activity(actor, uuid4(), ActivityQuery())

    repository.activity.assert_not_awaited()


async def test_retaining_a_members_role_leaves_no_activity() -> None:
    repository = AsyncMock()
    repository.role.side_effect = [Role.OWNER, Role.EDITOR]
    actor = Actor(uuid4(), frozenset())
    service = Collaboration(repository)

    await service.assign(actor, uuid4(), uuid4(), Role.EDITOR)

    repository.append_activity.assert_not_awaited()
    repository.commit.assert_not_awaited()
