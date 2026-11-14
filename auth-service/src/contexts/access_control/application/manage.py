"""Permission-checked administrative use cases."""

from uuid import UUID

from src.contexts.access_control.application.contracts import AdministrationRepository
from src.contexts.access_control.domain.catalogue import PERMISSIONS
from src.contexts.access_control.domain.value_objects import RoleName
from src.contexts.identity.application.contracts import Principal


class ManageAccess:
    """Validate role mutations before persistence."""

    def __init__(self, repository: AdministrationRepository) -> None:
        self._repository = repository

    async def role(
        self, actor: Principal, name: str, permissions: frozenset[str]
    ) -> None:
        if "roles:manage" not in actor.permissions:
            message = "Permission denied"
            raise PermissionError(message)
        RoleName(name)
        if not permissions.issubset(PERMISSIONS):
            message = "Unknown permission"
            raise ValueError(message)
        await self._repository.save_role(name, permissions)

    async def assign(
        self, actor: Principal, user_id: UUID, roles: tuple[str, ...]
    ) -> None:
        if "users:manage" not in actor.permissions:
            message = "Permission denied"
            raise PermissionError(message)
        if actor.id == user_id:
            message = "Self-modification of roles is not allowed"
            raise ValueError(message)
        for role in roles:
            RoleName(role)
        await self._repository.assign(user_id, roles)
