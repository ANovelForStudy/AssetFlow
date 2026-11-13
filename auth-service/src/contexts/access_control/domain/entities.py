from dataclasses import dataclass, field
from typing import final

from src.contexts.access_control.domain.errors import SystemRoleMutationError
from src.contexts.access_control.domain.value_objects import Permission, RoleId, RoleName
from src.shared.domain.aggregate import Aggregate


@final
@dataclass(eq=False, kw_only=True)
class Role(Aggregate[RoleId]):
    name: RoleName
    permissions: set[Permission] = field(default_factory=set)
    is_system: bool = False

    def grant(self, permission: Permission) -> None:
        self._ensure_mutable()
        self.permissions.add(permission)

    def revoke(self, permission: Permission) -> None:
        self._ensure_mutable()
        self.permissions.discard(permission)

    def allows(self, permission: Permission) -> bool:
        return permission in self.permissions

    def _ensure_mutable(self) -> None:
        if self.is_system:
            message = "System roles cannot be modified."
            raise SystemRoleMutationError(message)
