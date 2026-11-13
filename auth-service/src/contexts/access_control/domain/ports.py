from collections.abc import Iterable
from typing import Protocol

from src.contexts.access_control.domain.entities import Role
from src.contexts.access_control.domain.value_objects import RoleId, RoleName


class RoleRepository(Protocol):
    """Persistence boundary for RBAC role aggregates."""

    async def get(self, role_id: RoleId) -> Role | None: ...

    async def get_by_name(self, name: RoleName) -> Role | None: ...

    async def get_many(self, role_ids: Iterable[RoleId]) -> list[Role]: ...

    async def save(self, role: Role) -> None: ...
