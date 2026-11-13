from collections.abc import Iterable

from src.contexts.access_control.domain.entities import Role
from src.contexts.access_control.domain.value_objects import Permission


class AuthorizationService:
    """Calculates effective permissions from the roles assigned to a subject."""

    @staticmethod
    def resolve_permissions(roles: Iterable[Role]) -> frozenset[Permission]:
        return frozenset(permission for role in roles for permission in role.permissions)

    @classmethod
    def is_allowed(cls, roles: Iterable[Role], permission: Permission) -> bool:
        return permission in cls.resolve_permissions(roles)
