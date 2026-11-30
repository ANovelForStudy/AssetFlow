"""Workspace roles independent from global identity administration."""

from enum import StrEnum


class Role(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"

    def require(self, permission: str) -> None:
        """Enforce the workspace capability matrix."""
        allowed = {"assets:read"}
        if self in {Role.OWNER, Role.ADMIN, Role.EDITOR}:
            allowed.update({"assets:upload", "assets:delete", "collections:create"})
        if self in {Role.OWNER, Role.ADMIN}:
            allowed.update({
                "members:manage",
                "assets:restore",
                "assets:purge",
                "audit:read",
            })
        if permission not in allowed:
            raise PermissionError("Workspace permission denied")


def require_assignment(actor: Role, target: Role | None, desired: Role | None) -> None:
    """Keep the owner immutable and prevent administrators promoting peers."""
    actor.require("members:manage")
    if Role.OWNER in {target, desired}:
        raise PermissionError("Workspace ownership cannot be reassigned")
    if actor != Role.OWNER and (Role.ADMIN in {target, desired}):
        raise PermissionError("Only the owner can manage administrators")
