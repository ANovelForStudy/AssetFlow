"""Resource ownership and permission policies."""

from dataclasses import dataclass
from uuid import UUID

from src.contexts.asset.domain.entities import Asset


@dataclass(frozen=True, slots=True)
class Actor:
    """Authenticated identity resolved by the auth-service boundary."""

    id: UUID
    permissions: frozenset[str]
    display_name: str = ""

    def require(self, permission: str) -> None:
        """Deny operations absent from the effective capability set."""
        if permission not in self.permissions:
            raise PermissionError("Permission denied")

    def require_asset(self, asset: Asset, permission: str) -> None:
        """Require private ownership; global administration never bypasses it."""
        self.require(
            "assets:delete"
            if permission in {"assets:restore", "assets:purge"}
            else permission
        )
        if asset.owner_id != self.id:
            raise PermissionError("Asset access denied")
