"""Administration ports with transport-independent records."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class RoleView:
    name: str
    permissions: tuple[str, ...]
    system: bool


@dataclass(frozen=True, slots=True)
class UserView:
    id: UUID
    email: str
    username: str
    active: bool
    roles: tuple[str, ...]


class AdministrationRepository(Protocol):
    async def roles(self) -> list[RoleView]: ...
    async def users(self) -> list[UserView]: ...
    async def save_role(self, name: str, permissions: frozenset[str]) -> None: ...
    async def assign(self, user_id: UUID, roles: tuple[str, ...]) -> None: ...
