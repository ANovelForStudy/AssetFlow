"""Asset actions exposed to the workspace activity adapter."""

from enum import StrEnum


class AssetAction(StrEnum):
    UPLOADED = "asset.uploaded"
    TRASHED = "asset.trashed"
    RESTORED = "asset.restored"
    PURGED = "asset.purged"
