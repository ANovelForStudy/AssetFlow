from collections import deque
from uuid import uuid4

import allure
import pytest

from src.contexts.access_control.domain.entities import Role
from src.contexts.access_control.domain.errors import SystemRoleMutationError
from src.contexts.access_control.domain.services import AuthorizationService
from src.contexts.access_control.domain.value_objects import Permission, RoleId, RoleName
from src.shared.domain.event_collection import EventsCollection

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("Role-Based Access Control"),
]


def test_permissions_are_resolved_from_all_assigned_roles() -> None:
    read = Permission("assets:read")
    write = Permission("assets:write")
    reader = Role(
        id=RoleId(uuid4()),
        events_collection=EventsCollection(deque()),
        name=RoleName("reader"),
        permissions={read},
    )
    editor = Role(
        id=RoleId(uuid4()),
        events_collection=EventsCollection(deque()),
        name=RoleName("editor"),
        permissions={write},
    )

    assert AuthorizationService.is_allowed((reader, editor), read)
    assert AuthorizationService.is_allowed((reader, editor), write)
    assert AuthorizationService.resolve_permissions((reader, editor)) == frozenset(
        {read, write},
    )


def test_system_role_cannot_be_changed() -> None:
    role = Role(
        id=RoleId(uuid4()),
        events_collection=EventsCollection(deque()),
        name=RoleName("administrator"),
        is_system=True,
    )

    with pytest.raises(SystemRoleMutationError):
        role.grant(Permission("users:delete"))
